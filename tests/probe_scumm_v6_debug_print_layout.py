"""Research only: distinguish the native debug log from visible print channels."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio import scumm_room_notice
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

LABEL, ROOM, PANEL = "DEBUG PRINT LAYOUT WITNESS", "Service", "StatusPanel"
BASELINE, STYLED = "AS_DEBUG_PLAIN", "AS_DEBUG_STYLED"


def script():
    return (
        "dbgPrintBegin();", f'dbgPrint("{BASELINE}");',
        "dbgPrintBegin();", "dbgPrintAt(150,25);", "dbgPrintColor(7);",
        "dbgPrintClipped(247);", "dbgPrintCenter();", "dbgPrintLeft();",
        "dbgPrintOverhead();", "dbgPrintMumble();", "dbgPrintEnd();",
        f'dbgPrint("{STYLED}");', "breakXTimes(20);",
    )


def replay(folder, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def move_away():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    log = folder / "scummvm.log"
    area = (396, 203, 720, 278)
    move_away()
    time.sleep(.25)
    before = screenshot()
    before.save(folder / "debug-layout-before.png")
    click(VERBS["Open"])
    click(PANELS["status"][2])
    move_away()
    expected = [BASELINE, STYLED]
    until = time.monotonic() + 10
    while time.monotonic() < until:
        current = screenshot()
        seen = re.findall(r"DEBUG: (AS_DEBUG_[A-Z]+)", log.read_text(errors="replace"))
        if seen == expected:
            current.save(folder / "debug-layout-after.png")
            delta = ImageChops.difference(before.crop(area), current.crop(area))
            assert delta.getbbox() is None, delta.getbbox()
            time.sleep(.3)
            extra = screenshot()
            assert ImageChops.difference(before.crop(area), extra.crop(area)).getbbox() is None
            return {"log_messages": seen, "changed_pixels_at_authored_position": 0}
        time.sleep(.08)
    raise AssertionError((expected, log.read_text(errors="replace")[-2000:]))


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", scumm_room_notice.DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=LABEL)
    original = scumm_room_notice.emit_room_notice

    def replacement(step, indent, *args, **kwargs):
        if step.text != LABEL:
            return original(step, indent, *args, **kwargs)
        source = script()
        (output / "native-debug-print.scummc.txt").write_text("\n".join(source) + "\n")
        return "".join(indent + line + "\n" for line in source)

    with patch.object(scumm_room_notice, "emit_room_notice", replacement):
        archive = export_native_project(raw, upstream, output / "debug-print-layout.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = play_station(game, output / "stock", game / "project.json", service_check_only=True,
                            service_observer=replay, engine_debug=True)
    assert observed["service_check_passed"]
    (output / "stock-v6-debug-print-layout.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
