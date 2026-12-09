"""Observe the normal authored Pause and New Game actions in stock ScummVM."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab, ImageStat

from adventure_studio.scumm_dialogue_probe import _actor_body_measure, _click, run
from adventure_studio.scumm_launch import colored_item_pixels, door_center

KEY_RGB = (255, 220, 75)
NPC_RGB = (195, 40, 45)
SCENE = (192, 184, 832, 472)
DIALOG = (370, 332, 654, 425)


def key(name):
    subprocess.run(["xdotool", "key", name], check=True, timeout=5)


def park_cursor():
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)


def difference(first, second):
    return sum(ImageStat.Stat(ImageChops.difference(first, second)).mean)


def witness(output, process, _note):
    def wait(label, predicate, timeout=20):
        end = time.monotonic() + timeout
        while process.poll() is None and time.monotonic() < end:
            img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if predicate(img):
                img.save(output / f"scummvm-{label}.png")
                return img
            time.sleep(.15)
        img.save(output / f"scummvm-{label}-missing.png")
        raise AssertionError(f"Native game did not reach {label}")

    def item_state(label, image, expected):
        image.save(output / f"scummvm-{label}.png")
        count = colored_item_pixels(output, label, KEY_RGB, inventory=True)
        return count >= 40 if expected else count < 10

    def choose_verb(verb_y, target):
        _click(414, verb_y)
        time.sleep(.25)
        subprocess.run(["xdotool", "mousemove", str(target[0]), str(target[1]), "sleep", ".15",
                        "click", "1"], check=True, timeout=5)
        park_cursor()

    park_cursor()
    target = door_center(output, "reward-repeated")
    plain = wait("menu-playing", lambda i: item_state("menu-playing", i, True)).crop(DIALOG)
    # Obtain the actual PauseDialog reference from this stock interpreter's
    # ordinary Pause key, rather than relying on a particular theme/font.
    key("space")
    stock = wait("menu-stock-pause", lambda i: difference(i.crop(DIALOG), plain) > 20).crop(DIALOG)
    key("space")
    wait("menu-stock-resumed", lambda i: difference(i.crop(DIALOG), stock) > 20)
    choose_verb(534, target)  # Push
    scripted = wait("menu-authored-pause", lambda i: difference(i.crop(DIALOG), stock) < 14)
    pause_distance = difference(scripted.crop(DIALOG), stock)
    key("space")
    wait("menu-authored-resumed", lambda i: difference(i.crop(DIALOG), stock) > 20
         and item_state("menu-authored-resumed", i, True))
    choose_verb(562, target)  # Pull
    wait("menu-restarted-without-key", lambda i: item_state("menu-restarted-without-key", i, False))
    # Continue the original regression, beginning by earning its usual key again.
    def npc_ready(image):
        image.save(output / "scummvm-menu-npc.png")
        count, center = _actor_body_measure(output, "menu-npc", NPC_RGB, SCENE)
        return count >= 1200 and center is not None
    wait("menu-npc", npc_ready)
    _, center = _actor_body_measure(output, "menu-npc", NPC_RGB, SCENE)
    _click(330, 560)
    time.sleep(.25)
    _click(*center)
    wait("menu-key-earned-again", lambda i: item_state("menu-key-earned-again", i, True))
    # Let the speech line finish before the regular probe selects Pick Up.
    time.sleep(3)
    return {"pause_matches_stock": True, "pause_delta": pause_distance,
            "key_retained_on_resume": True, "key_reset_on_new_game": True}


def verify(output):
    report = json.loads((output / "browser-menu-report.json").read_text())
    archive, saved = output / "adventure.zip", output / "menu.studio.json"
    assert report["passed"] and report["reopen_width"] == 430
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert hashlib.sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as zip_file:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(zip_file.read(name))
    linked = {name: hashlib.sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert linked == report["linked_sha256"]
    played = run(game, output / "gameplay", reward_rgb=KEY_RGB, bound_actor_rgb=NPC_RGB,
                 bound_actor_region=SCENE, lighthouse_before_note_observer=witness)
    endings = [played["uninterrupted_native_ending_exit_code"], played["loaded_native_ending_exit_code"]]
    assert played["passed"] and endings == [0, 0]
    assert linked == {name: hashlib.sha256((game / name).read_bytes()).hexdigest() for name in names}
    (output / "native-menu-report.json").write_text(json.dumps({
        "passed": True, "linked_sha256": linked, "ending_exit_codes": endings, **played["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
