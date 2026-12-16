"""Common text in distinct native channels, prepared through the Studio model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_room_notice import RASTER_TEXT_KIND, ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

ROOM, PANEL, TEXT = "Service", "StatusPanel", "RELAY READY"
ACTIONS = ((ROOM_NOTICE_KIND, 165, 45, "left", 7),
           (ROOM_NOTICE_KIND, 165, 75, "center", 4),
           (ROOM_NOTICE_KIND, None, None, None, None),
           (RASTER_TEXT_KIND, 165, 108, "left", 3))
DEFAULT_REGION = (192, 184, 832, 261)
ANCHOR = 192 + 2 * 165


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ROOM_NOTICE_KIND,
                               None, None, None, None, subtitle=TEXT)
    for kind, x, y, _, _ in ACTIONS:
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", kind,
                                   None, None, None, None, x, y, subtitle=TEXT)
    return story, raw


def colored_bounds(frame, baseline, area, wanted):
    crop, old = frame.crop(area), baseline.crop(area)
    points = [(area[0] + i % crop.width, area[1] + i // crop.width)
              for i, (actual, previous) in enumerate(zip(crop.getdata(), old.getdata()))
              if actual != previous and max(abs(a - b) for a, b in zip(actual, wanted)) <= 12]
    if len(points) < 25:
        return None
    xs, ys = zip(*points)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(points)]


def observe(palette, folder, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def absolute_delta(frame, reference, area):
        return ImageChops.difference(frame.crop(area), reference.crop(area)).convert("RGB")

    def await_frame(name, condition):
        until = time.monotonic() + 12
        while time.monotonic() < until:
            seen = screenshot()
            if value := condition(seen):
                seen.save(folder / (name + ".png"))
                return value
            time.sleep(.045)
        seen.save(folder / (name + "-missing.png"))
        raise AssertionError(name)

    def move_away():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        move_away()

    def ink(frame, background):
        delta = absolute_delta(frame, background, DEFAULT_REGION)
        return delta if sum(delta.convert("L").histogram()[20:]) >= 70 else None

    move_away()
    time.sleep(.25)
    original = screenshot()
    press("Close")
    plain_before = await_frame("plain-before", lambda frame: ink(frame, original))
    clean = await_frame("plain-cleared", lambda frame: [frame] if ink(frame, original) is None else None)[0]

    def find_color(name, y, slot):
        top = 184 + 2 * y
        return await_frame(name, lambda frame: colored_bounds(frame, clean, (396, top - 4, 755, top + 34), palette[slot]))

    press("Open")
    left = find_color("authored-left", 45, 7)
    center = find_color("authored-center", 75, 4)
    plain_after = await_frame("plain-after", lambda frame: ink(frame, clean))
    raster = find_color("authored-raster", 108, 3)
    assert abs(left[0] - ANCHOR) <= 10
    assert center[0] < ANCHOR - 15 and center[2] > ANCHOR + 15
    assert abs(raster[0] - ANCHOR) <= 10
    assert ImageChops.difference(plain_before, plain_after).getbbox() is None
    return {"left": left, "center": center, "raster": raster, "default_style_unchanged": True}
