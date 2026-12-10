"""Research only: a cue checks the current puzzle state after a real delay."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_cue_condition import ContinueCueIf
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

ROOM, PANEL = "Service", "StatusPanel"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Wartungsprüfung")
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:ProbeCueStarted", amount=1)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=3)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:ProbeCueReached", amount=1)
    raw, observer = save_room_cue(raw, ROOM, None, "Unabhängige Messung")
    raw = edit_room_cue_action(raw, ROOM, observer, "steps", "append", kind="Warten", amount=4)
    raw = edit_room_cue_action(raw, ROOM, observer, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:ProbeOtherReached", amount=1)
    for verb, value in (("Open", 1), ("Close", 0)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:ProbeLivePermission", value)
    for identifier in (cue, observer):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, identifier, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_FLOW_CHANGED")
    return story, raw


def trace(label):
    return f'dbgPrintBegin(); dbgPrint("AS_FLOW_{label}");'


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    original = scumm_toolchain.inject_interaction_sequences
    sym = lambda name: "ASGameVar_" + name
    gate = ContinueCueIf("ProbeLivePermission", "==", 1).scummc(sym)

    def replacement(source, room, *args, **kwargs):
        rendered = original(source, room, *args, **kwargs)
        if room != ROOM:
            return rendered
        out = []
        replacements = {
            "ASGameVar_ProbeCueStarted = 1;": trace("STARTED"),
            "ASGameVar_ProbeCueReached = 1;": gate + " " + trace("REACHED"),
            "ASGameVar_ProbeOtherReached = 1;": trace("OTHER"),
        }
        for exact, new in replacements.items():
            assert rendered.count(exact) == 1, exact
            rendered = rendered.replace(exact, exact + " " + new if exact not in ("ASGameVar_ProbeCueReached = 1;",)
                                        else new + " " + exact)
            out.append(new)
        (output / "native-cue-condition.scummc.txt").write_text("\n".join(out) + "\n")
        return rendered

    with patch.object(scumm_toolchain, "inject_interaction_sequences", replacement):
        archive = export_native_project(raw, upstream, output / "cue-condition.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        log = folder / "scummvm.log"

        def markers():
            assert process.poll() is None
            return re.findall(r"DEBUG: (AS_FLOW_[A-Z]+)", log.read_text(errors="replace"))

        def wait_labels(expected):
            until = time.monotonic() + 10
            while time.monotonic() < until:
                seen = markers()
                if seen == expected:
                    return
                assert seen == expected[:len(seen)], (expected, seen)
                time.sleep(.055)
            raise AssertionError((expected, markers()))

        click(VERBS["Open"])
        click(PANELS["status"][2])
        wait_labels(["AS_FLOW_STARTED"])
        click(VERBS["Close"])
        click(PANELS["status"][2])
        first = ["AS_FLOW_STARTED", "AS_FLOW_CHANGED", "AS_FLOW_OTHER"]
        wait_labels(first)
        click(VERBS["Open"])
        click(PANELS["status"][2])
        expected = first + ["AS_FLOW_STARTED", "AS_FLOW_REACHED", "AS_FLOW_OTHER"]
        wait_labels(expected)
        return {"events": expected}

    tested = play_station(game, output / "stock", game / "project.json", service_check_only=True,
                          service_observer=observe, engine_debug=True)
    assert tested["service_check_passed"]
    (output / "stock-v6-cue-condition.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **tested["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
