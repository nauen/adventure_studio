"""Research only: distinguish actual SCUMM v6 text layout from parser aliases."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio import scumm_room_notice
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

LABEL = "SCUMM TEXT LAYOUT WITNESS"
ROOM = "Service"
PANEL = "StatusPanel"
TEXT = "RELAY READY"
ORIGIN_X, ORIGIN_Y = 192, 184
SCALE = 2


def script():
    # Keep one known default and temporarily change it. End stores, Begin
    # restores. Both use the same text and the same horizontal anchor.
    return f'''printBegin();
printAt(165,45);
printLeft();
printColor(7);
printEnd();
print("{TEXT}");
waitForMessage();
breakXTimes(15);
printBegin();
printAt(165,75);
printCenter();
printColor(4);
print("{TEXT}");
waitForMessage();
breakXTimes(15);
printBegin();
print("{TEXT}");
waitForMessage();
breakXTimes(15);
cursorPrintBegin();
cursorPrintAt(165,108);
cursorPrintLeft();
cursorPrintColor(3);
cursorPrint("{TEXT}");
breakXTimes(15);
'''


def pixel_bounds(frame, baseline, area, wanted, *, tolerance=12):
    left, top, right, bottom = area
    source = frame.crop(area)
    previous = baseline.crop(area)
    changed = [
        (left + i % source.width, top + i // source.width)
        for i, (now, before) in enumerate(zip(source.getdata(), previous.getdata()))
        if now != before and max(abs(actual - target) for actual, target in zip(now, wanted)) <= tolerance
    ]
    if len(changed) < 25:
        return None
    xs, ys = zip(*changed)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(changed)]


def replay(palette, folder, process):
    def screenshot():
        assert process.poll() is None, "ScummVM closed during the text probe"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def move_away():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_result(label, y, color):
        pos_y = ORIGIN_Y + SCALE * y
        area = (396, pos_y - 4, 755, pos_y + 34)
        limit = time.monotonic() + 14
        while time.monotonic() < limit:
            seen = screenshot()
            if bounds := pixel_bounds(seen, baseline, area, palette[color]):
                seen.save(folder / (label + ".png"))
                return bounds
            time.sleep(.045)
        seen.save(folder / (label + "-missing.png"))
        raise AssertionError((label, y, color, palette[color]))

    move_away()
    time.sleep(.25)
    baseline = screenshot()
    baseline.save(folder / "text-layout-baseline.png")
    click(VERBS["Open"])
    click(PANELS["status"][2])
    move_away()
    left = await_result("left-magenta", 45, 7)
    center = await_result("center-green", 75, 4)
    inherited = await_result("inherited-magenta", 45, 7)
    raster = await_result("raster-yellow", 108, 3)
    anchor = ORIGIN_X + SCALE * 165
    assert abs(left[0] - anchor) <= 10, (left, anchor)
    assert center[0] < anchor - 15 and center[2] > anchor + 15, (center, anchor)
    assert abs(raster[0] - anchor) <= 10, (raster, anchor)
    assert inherited[:4] == left[:4], (inherited, left)
    return {"left": left, "center": center, "inherited": inherited, "raster": raster}


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", scumm_room_notice.ROOM_NOTICE_KIND,
                               None, None, None, None, subtitle=LABEL)
    room = next(item for item in parse_document(raw).rooms if item.name == ROOM)
    original = scumm_room_notice.emit_room_notice

    def replacement(step, indent, *args, **kwargs):
        if step.text != LABEL:
            return original(step, indent, *args, **kwargs)
        source = script()
        (output / "native-text-layout.scummc.txt").write_text(source)
        return "".join(indent + line + "\n" for line in source.splitlines())

    with patch.object(scumm_room_notice, "emit_room_notice", replacement):
        archive = export_native_project(raw, upstream, output / "text-layout.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = play_station(game, output / "stock", game / "project.json", service_check_only=True,
                            service_observer=lambda folder, process: replay(room.palette, folder, process))
    assert observed["service_check_passed"]
    (output / "stock-v6-text-layout.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
