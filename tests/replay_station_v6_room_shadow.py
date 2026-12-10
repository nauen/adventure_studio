"""Observe the shadow of a walking actor in the ordinary browser export."""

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

ORIGINAL = (232, 310, 280, 350)
DESTINATION = (312, 310, 360, 350)
# The robot's idle head animates; its torso below the animation remains a pixel control.
ROBOT = (740, 415, 795, 451)
AMBIENT = (380, 311, 399, 329)
ORANGE = ACTORS["technician"][0]
SHADOW = (39, 49, 62)


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the room shadow proof"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def parked():
        # Keep the crosshair out of the three witnesses and inside the game.
        run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def act(verb):
        click((392, 524) if verb == "Push" else VERBS[verb])
        time.sleep(.15)
        click(PANELS["status"][2])
        parked()

    def ink(image, box, color):
        # Stock ScummVM's RGB565 output renders the orange source as
        # (230, 121, 41), so use the established native palette tolerance.
        return color_mask(image, box, color, 8).histogram()[255]

    def expect(name, test):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            image = frame()
            if test(image):
                image.save(output / (name + ".png"))
                return image
            time.sleep(.08)
        frame().save(output / (name + "-failure.png"))
        raise AssertionError(f"Native room shadow: {name} not observed")

    parked()
    initial = expect("original-color", lambda image: ink(image, ORIGINAL, ORANGE) >= 500)
    assert ink(initial, DESTINATION, SHADOW) < 20, "shadow contrast must not be present before the input"
    act("Open")
    expect("shadow-before-movement", lambda image: ink(image, ORIGINAL, SHADOW) >= 380
           and ink(image, ORIGINAL, ORANGE) < 20)
    act("Pull")
    dark = expect("walk-with-room-shadow", lambda image: ink(image, DESTINATION, SHADOW) >= 380
                  and ink(image, DESTINATION, ORANGE) < 20 and ink(image, ORIGINAL, ORANGE) < 20)
    for box in (ROBOT, AMBIENT):
        assert ImageChops.difference(initial.crop(box), dark.crop(box)).getbbox() is None, "unrelated pixels changed"
    act("Close")
    # The sentence dispatcher settles over more than one mouse event.
    time.sleep(1.7)
    act("Push")
    restored = expect("restored-actor", lambda image: ink(image, ORIGINAL, ORANGE) >= 500
                      and ink(image, DESTINATION, SHADOW) < 20)
    for box in (ROBOT, AMBIENT):
        assert ImageChops.difference(initial.crop(box), restored.crop(box)).getbbox() is None
    return {"shadow_pixels": ink(dark, DESTINATION, SHADOW), "room_and_robot_unchanged": True, "actor_restored": True}


def replay(output):
    metadata = json.loads((output / "browser-room-shadow.json").read_text())
    archive = output / "adventure.zip"
    assert metadata["passed"] and metadata["reopen_width"] == 430
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]
    assert (output / "desktop.zip").read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name, digest in metadata["linked_sha256"].items():
            assert sha256(linked.read(name)).hexdigest() == digest, name
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    proof = play_station(game, output / "room-shadow", game / "project.json", service_observer=observe, service_check_only=True)
    assert proof["service_check_passed"]
    endings = play_station(game, output / "both-endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"] and endings["native_checkpoint_unchanged"]
    (output / "native-room-shadow.json").write_text(json.dumps({
        "passed": True, **metadata, **proof["service_observation"], "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
