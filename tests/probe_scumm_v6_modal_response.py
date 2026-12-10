"""Source-only v6 probe: does closing the authorable banner preserve the key?"""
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

from PIL import ImageGrab

from adventure_studio import scumm_room_notice
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_modal_message import BODY

LABEL = "CONFIRM TERMINAL"
RESULT = re.compile(r"AS-MODAL ([+-]?\d+)")


def observe(folder, process):
    log = folder / "scummvm.log"

    def snapshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def shown():
        return sum(r > 220 and g > 175 and b < 115 for r, g, b in snapshot().crop(BODY).getdata()) >= 100

    def wait(check, deadline):
        t = time.monotonic() + deadline
        while time.monotonic() < t:
            if value := check():
                return value
            time.sleep(.045)
        return None

    def keys():
        return [int(key) for key in RESULT.findall(log.read_text(errors="replace"))]

    baseline = keys()
    assert not baseline
    outcomes = {}
    for key in ("Return", "Escape", "y", "n"):
        click((232, 565))
        click(PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
        assert wait(shown, 8), f"System banner did not open for {key}"
        before = keys()
        subprocess.run(["xdotool", "key", key], check=True, timeout=5)
        emitted = wait(lambda: keys()[len(before):], 2)
        still_open = shown()
        if emitted is None:
            subprocess.run(["xdotool", "key", "Return"], check=True, timeout=5)
            recovery = wait(lambda: keys()[len(before):], 8)
            assert recovery is not None, f"Native key {key} left banner unresponsive"
        else:
            assert len(emitted) == 1
            recovery = None
        assert wait(lambda: not shown(), 8)
        outcomes[key] = {"returned": emitted[0] if emitted else None,
                         "still_open_at_two_seconds": still_open, "return_recovery": recovery}
        time.sleep(.2)
    assert outcomes["Return"]["returned"] == 13, outcomes
    return outcomes


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", scumm_room_notice.MODAL_TEXT_KIND,
                               None, None, None, None, subtitle=LABEL)
    original = scumm_room_notice.emit_room_notice

    def emit(step, indent, *args, **kwargs):
        source = original(step, indent, *args, **kwargs)
        return (source + indent + 'dbgPrint("AS-MODAL %i{VAR_KEYPRESS}");\n'
                if step.text == LABEL else source)

    with patch.object(scumm_room_notice, "emit_room_notice", emit):
        archive = export_native_project(raw, upstream, output / "station-modal-source-probe.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    result = play_station(game, output / "stock", game / "project.json",
                          service_check_only=True, service_observer=observe, engine_debug=True)
    assert result["service_check_passed"]
    (output / "stock-modal-response.json").write_text(json.dumps({
        "archived_sha256": sha256(archive.read_bytes()).hexdigest(),
        "ordinary_studio_return_value_control": False,
        "keys": result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
