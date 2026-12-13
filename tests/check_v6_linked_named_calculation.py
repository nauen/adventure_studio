"""Drive the ordinary model, room compiler and linked native result before browser authoring."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    NAMED_CALCULATION_KIND, append_sequence_step, save_named_calculation, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"


def authored_station():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, identifier = save_named_calculation(raw, None, "Wartungswert", ("Messwert",),
                                             ("+", ("*", "Messwert", 2), 1))
    for verb, value, target in (("Open", 20, "CalibrationA"), ("Close", 8, "CalibrationB")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, NAMED_CALCULATION_KIND, identifier,
                                   None, "var:" + target, None, subtitle=(value,))
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND, None, None,
                               None, None, subtitle="AS_CALIBRATION_DONE")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:CalibrationA", 41,
                                 second_target="var:CalibrationB", second_value=17)
    return story, raw, identifier


def check(upstream, output):
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, run
    from replay_station_cue_capture import VERBS
    import json
    import time

    _, raw, _ = authored_station()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), build / "resources")
    linked = compile_story_game(build, upstream, output / "linked")

    def witness(folder, process):
        for label in ("Open", "Close", "Pull"):
            _click(*VERBS[label])
            _click(*PANELS["status"][2])
            time.sleep(.28)
        log = folder / "scummvm.log"
        deadline = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < deadline:
            if "DEBUG: AS_CALIBRATION_DONE" in log.read_text(errors="replace"):
                return {"first": 41, "second": 17}
            time.sleep(.1)
        raise AssertionError("The live condition did not read both distinct formula results")

    observed = run(linked, output / "observed", build / "project.json", service_observer=witness,
                   service_check_only=True, engine_debug=9)
    ref = run(linked, output / "reference", build / "project.json")
    assert observed["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "named-result.json").write_text(json.dumps({**observed["service_observation"],
                                                          "both_endings_passed": True,
                                                          "checkpoint_unchanged": True}, indent=2) + "\n")


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
