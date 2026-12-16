"""Re-use a room prop in the exact game exported from the normal Studio."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageDraw, ImageGrab

from adventure_studio.scumm_dialogue_probe import color_mask
from adventure_studio.scumm_station_probe import ITEMS, PANELS, _click, _walk_click, close_rgb, run

# Native 320x200 rendered twice at (192,184) on the Station Xvfb screen.
DESTINATION, ORIGINAL = (416, 344, 448, 376), (608, 328, 640, 360)
LAMP, OPEN_MARKER = (225, 80, 180), (85, 205, 150)
SERVICE, CONTROL = (80, 105, 125), (65, 88, 120)
CAPTION_AREA = (192, 184, 832, 432)


def caption_pixels(image):
    # Road sets Ego speech to palette slot 7, the same ink as the magenta
    # prop and relay. Exclude both rectangles and the native action bar.
    ink = color_mask(image, CAPTION_AREA, LAMP, 9)
    for box in (DESTINATION, ITEMS["relay"][1]):
        l, t, r, b = box
        ImageDraw.Draw(ink).rectangle((l-192,t-184,r-193,b-185), fill=0)
    return ink.histogram()[255]


def observe(output, process):
    def capture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def lamp(image, region):
        return sum(count for count, value in image.crop(region).getcolors(1024)
                   if close_rgb(value, LAMP, 9))

    def wait(label, condition):
        until = time.monotonic() + 12
        while time.monotonic() < until:
            image = capture()
            if condition(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.08)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(label)

    def act(verb, obj):
        _click(*verb)
        _click(*obj)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def room(image, color):
        return close_rgb(image.getpixel((208,224)), color, 8)

    def empty(image):
        return lamp(image, DESTINATION) < 10 and lamp(image, ORIGINAL) < 10

    def displayed(image):
        return (lamp(image, DESTINATION) > 800 and lamp(image, ORIGINAL) < 10
                and close_rgb(image.getpixel((400,192)), OPEN_MARKER, 8))

    initial = capture()
    assert room(initial, SERVICE) and empty(initial)
    initial.save(output / "service-before-use.png")
    act((230,534), PANELS["status"][2])
    visible = wait("prop-placed-at-authored-target", displayed)
    assert caption_pixels(visible) < 20
    act((335,534), (432,360))
    spoken = wait("prop-description-reachable", lambda f: displayed(f) and caption_pixels(f) >= 75)
    wait("prop-description-clears", lambda f: displayed(f) and caption_pixels(f) < 20)
    _walk_click(240,400)
    wait("original-in-its-own-room", lambda f: room(f, CONTROL) and lamp(f, ORIGINAL)>800)
    _walk_click(768,400)
    wait("not-retained-in-destination", lambda f: room(f, SERVICE) and empty(f))
    act((230,534), PANELS["status"][2])
    until = time.monotonic() + 1.5
    while not displayed(capture()) and time.monotonic() < until:
        time.sleep(.08)
    if empty(capture()):
        act((230,534), PANELS["status"][2])
    again = wait("fresh-action-loads-same-prop", displayed)
    return {"pixels": lamp(visible, DESTINATION), "reloaded_pixels": lamp(again, DESTINATION),
            "caption_pixels": caption_pixels(spoken), "source_intact": True}


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((browser / "browser-room-prop.json").read_text())
    project, archive = browser / "station-prop.studio.json", browser / "adventure.zip"
    assert metadata["passed"] and metadata["mobile_fresh_reopen"]
    assert sha256(project.read_bytes()).hexdigest() == metadata["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == metadata["linked_sha256"][name]
    scoped = run(game, output / "prop", game / "project.json",
                 service_check_only=True, service_observer=observe)
    assert scoped["service_check_passed"]
    ends = run(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-room-prop.json").write_text(json.dumps({
        **metadata, "observation": scoped["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(*map(Path,sys.argv[1:]))
