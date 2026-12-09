"""Observe saved and discarded verb sets in stock ScummVM from the Studio download."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as lighthouse
from adventure_studio.scumm_launch import close_rgb, door_center

RESTORED = ((211, 525, 268, 547), (288, 525, 380, 547))  # Open, Look at
DISCARDED = ((211, 498, 270, 520), (211, 553, 278, 575))  # Give, Close
PRESERVED = ((290, 498, 378, 520), (390, 525, 450, 547))  # Pick up, Push
INK = (123, 68, 180)
SENTENCE = (359, 472, 500, 494)


def witness(output, process, _note):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def labels(image):
        return [sum(count for count, color in image.crop(region).getcolors(2048)
                    if close_rgb(color, INK, tolerance=12))
                for region in (*RESTORED, *DISCARDED, *PRESERVED)]

    def wait(name, predicate):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            img = take()
            counts = labels(img)
            if predicate(img, counts):
                img.save(output / f"scummvm-{name}.png")
                return img, counts
            time.sleep(.10)
        img.save(output / f"scummvm-{name}-missing.png")
        raise AssertionError(f"{name}: latest verb pixel counts {counts}")

    target = door_center(output, "reward-repeated")

    def act(y):
        _click(414, y)
        time.sleep(.25)
        subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    _, initial = wait("verbs-before", lambda _img, counts: min(counts) >= 40)
    act(534)  # Push: save both sets and discard the second one.
    _, hidden = wait("verbs-hidden", lambda _img, counts: max(counts[:4]) < 10 and min(counts[4:]) >= 40)
    act(562)  # Pull: restore both; only the first set still exists.
    restored_image, restored = wait("verbs-restored", lambda _img, counts: counts[:2] == initial[:2]
                                   and max(counts[2:4]) < 10 and min(counts[4:]) >= 40)
    subprocess.run(["xdotool", "key", "o"], check=True, timeout=5)
    wait("restored-open-shortcut", lambda img, _counts: ImageChops.difference(
        img.crop(SENTENCE), restored_image.crop(SENTENCE)).getbbox() is not None)
    return {"before": initial, "hidden": hidden, "restored": restored,
            "restored_keyboard_selection": True}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(output):
    browser = json.loads((output / "browser-verb-snapshot-report.json").read_text())
    archive, saved = output / "adventure.zip", output / "verb-snapshot.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game, gameplay = output / "game", output / "gameplay"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in names}
    assert hashes == browser["linked_sha256"]
    played = lighthouse(game, gameplay, reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                        bound_actor_region=(192, 184, 832, 472), lighthouse_before_note_observer=witness)
    endings = [played["uninterrupted_native_ending_exit_code"], played["loaded_native_ending_exit_code"]]
    assert played["passed"] and endings == [0, 0]
    assert hashes == {name: digest(game / name) for name in names}
    (output / "native-verb-snapshot-report.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, **played["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
