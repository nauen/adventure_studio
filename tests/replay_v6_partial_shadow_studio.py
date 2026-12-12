"""Measure both sides of the same shadow in the unchanged linked SCUMM v6 game."""
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import run
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import ACTORS, PANELS, color_mask, run as play_station
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS


LEFT = (232, 310, 256, 350)
RIGHT = (256, 310, 280, 350)
ORANGE = ACTORS["technician"][0]
MAPPED = (39, 49, 62)


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the partial shadow proof"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def act(verb):
        click((392, 524) if verb == "Push" else VERBS[verb])
        time.sleep(.15)
        click(PANELS["status"][2])
        parked()

    def ink(image, box, color):
        return color_mask(image, box, color, 8).histogram()[255]

    def expect(name, test):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            image = frame()
            if test(image):
                image.save(output / (name + ".png"))
                return image
            time.sleep(.1)
        frame().save(output / (name + "-failure.png"))
        raise AssertionError(f"Native partial shadow: {name} not observed")

    parked()
    initial = expect("both-halves-covered", lambda shot: all(ink(shot, area, ORANGE) >= 75 for area in (LEFT, RIGHT)))
    act("Open")
    before = expect("identity-shadow", lambda shot: all(ink(shot, area, ORANGE) < 10
                                                        and ink(shot, area, MAPPED) < 10 for area in (LEFT, RIGHT)))
    act("Close")
    time.sleep(.55)
    act("Pull")
    time.sleep(2)
    act("Push")
    after = expect("only-left-mapped", lambda shot: ink(shot, LEFT, MAPPED) >= 100)
    assert ink(after, RIGHT, MAPPED) < 10, "Unselected palette index mapped"
    assert ImageChops.difference(before.crop(RIGHT), after.crop(RIGHT)).getbbox() is None
    return {"pre_shadow_covered_left": ink(initial, LEFT, ORANGE),
            "pre_shadow_covered_right": ink(initial, RIGHT, ORANGE),
            "mapped_left": ink(after, LEFT, MAPPED), "mapped_right": ink(after, RIGHT, MAPPED),
            "right_pixel_equal": True}


def replay(output):
    meta = json.loads((output / "browser-partial-shadow.json").read_text())
    archive = output / "adventure.zip"
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert archive.read_bytes() == (output / "desktop.zip").read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name, digest in meta["linked_sha256"].items():
            assert sha256(linked.read(name)).hexdigest() == digest, name
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    measure = play_station(game, output / "partial-shadow", game / "project.json",
                           service_observer=observe, service_check_only=True)
    assert measure["service_check_passed"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"]
    (output / "native-partial-shadow.json").write_text(json.dumps({
        **meta, **measure["service_observation"], "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
