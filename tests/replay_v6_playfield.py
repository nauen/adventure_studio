"""Measure the authored split, restoration, and hidden verb state in unchanged ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _push_terminal, run as lighthouse
from adventure_studio.scumm_launch import close_rgb, door_center
from replay_v6_verb_snapshot import DISCARDED, INK, PRESERVED, SENTENCE

ART = (230, 226, 405, 344)
SHIFTED_ART = (230, 258, 405, 376)


def observe(output, process, _note):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def labels(img):
        return tuple(sum(close_rgb(rgb, INK, tolerance=12) for rgb in img.crop(box).getdata())
                     for box in (DISCARDED[0], *PRESERVED))

    def error(left, right):
        d = ImageChops.difference(left, right)
        return sum(i % 256 * count for i, count in enumerate(d.histogram()))

    def wait(label, predicate):
        end = time.monotonic() + 16
        while time.monotonic() < end:
            img = take()
            if predicate(img):
                img.save(output / f"playfield-{label}.png")
                return img
            time.sleep(.08)
        img.save(output / f"playfield-{label}-missing.png")
        raise AssertionError(f"Native playfield frame not observed: {label}; verb pixels {labels(img)}")

    target = door_center(output, "reward-repeated")

    def act(x, y):
        _click(x, y)
        time.sleep(.25)
        subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    initial = wait("initial", lambda img: min(labels(img)) >= 40)
    act(414, 562)
    hidden = wait("give-hidden", lambda img: labels(img)[0] < 10 and min(labels(img)[1:]) >= 40)
    background = hidden.crop(ART)

    def partitioned(img):
        return error(background, img.crop(SHIFTED_ART)) == 0 and error(background, img.crop(ART)) > 0

    def restored(img):
        return error(background, img.crop(ART)) == 0 and labels(img) == labels(hidden)

    _push_terminal(*target)
    shifted = wait("shifted", partitioned)
    normal = wait("normal-end", restored)
    _push_terminal(*target)
    wait("shifted-again", partitioned)
    moment = time.monotonic()
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    skipped = wait("escape-restored", restored)
    duration = time.monotonic() - moment
    assert duration < 2.5, f"Escape restore did not beat the 6-second scene: {duration}"
    act(239, 562)
    fully_restored = wait("give-restored", lambda img: labels(img) == labels(initial))
    subprocess.run(["xdotool", "key", "o"], check=True, timeout=5)
    wait("keyboard-after-restoration", lambda img: error(img.crop(SENTENCE), fully_restored.crop(SENTENCE)) > 0)
    return {"art_shift_error": error(background, shifted.crop(SHIFTED_ART)),
            "normal_verb_pixels": labels(normal), "escape_verb_pixels": labels(skipped),
            "restored_give_pixels": labels(fully_restored)[0], "escape_seconds": duration}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(output):
    browser = json.loads((output / "browser-playfield-report.json").read_text())
    archive, saved = output / "adventure.zip", output / "playfield.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    linked_names = ("tentacle.000", "tentacle.001", "project.json")
    with ZipFile(archive) as linked:
        for name in (*linked_names, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in linked_names}
    assert hashes == browser["linked_sha256"]
    played = lighthouse(game, output / "playback", reward_rgb=(255, 220, 75),
                        bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                        lighthouse_before_note_observer=observe)
    endings = [played["uninterrupted_native_ending_exit_code"], played["loaded_native_ending_exit_code"]]
    assert played["passed"] and endings == [0, 0]
    assert hashes == {name: digest(game / name) for name in linked_names}
    (output / "native-playfield-report.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "endings": endings,
        **played["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
