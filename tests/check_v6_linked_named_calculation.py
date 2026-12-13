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


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND, None, None,
                               None, None, subtitle="AS_CALIBRATION_DONE")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:CalibrationA", 41,
                                 second_target="var:CalibrationB", second_value=17)
    return story, raw


def authored_station():
    story, raw = seed()
    raw, identifier = save_named_calculation(raw, None, "Wartungswert", ("Messwert",),
                                             ("+", ("*", "Messwert", 2), 1))
    for verb, value, target in (("Open", 20, "CalibrationA"), ("Close", 8, "CalibrationB")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, NAMED_CALCULATION_KIND, identifier,
                                   None, "var:" + target, None, subtitle=(value,))
    return story, raw, identifier


def check(upstream, output):
    _, raw, _ = authored_station()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), build / "resources")
    linked = compile_story_game(build, upstream, output / "linked")

    check_linked(linked, build / "project.json", output)


def check_linked(linked, project, output):
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, run
    from replay_station_cue_capture import VERBS
    import json
    import time
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from PIL import ImageGrab
    import re

    resource = next(linked.glob("*.001"))
    data = bytes(byte ^ 0x69 for byte in resource.read_bytes())
    block, = (chunk for chunk in _descendants(parse_chunks(data))
              if chunk.tag == "OBCD" and b"AS_CALIBRATION_DONE" in data[chunk.offset:chunk.end])
    header, = block.find("CDHD")
    panel_id = int.from_bytes(data[header.offset + 8:header.offset + 10], "little")

    def witness(folder, process):
        log = folder / "scummvm.log"

        def wait_for(offset, predicate, seconds, label):
            deadline = time.monotonic() + seconds
            while process.poll() is None and time.monotonic() < deadline:
                with log.open("rb") as stream:
                    stream.seek(offset)
                    seen = stream.read().decode(errors="replace")
                if predicate(seen):
                    return
                time.sleep(.07)
            ImageGrab.grab().save(folder / f"missing-{label}.png")
            raise AssertionError(f"Native input or witness missing: {label} (target object {panel_id})")

        for label, command in (("Open", 4), ("Close", 7), ("Pull", 9)):
            for _ in range(3):
                offset = log.stat().st_size
                _click(*VERBS[label])
                try:
                    wait_for(offset, lambda seen: f"Area=1 cmd={command} button=" in seen, 1.2, label)
                    break
                except AssertionError:
                    continue
            else:
                raise AssertionError(f"Verb selection not confirmed: {label}")
            offset = log.stat().st_size
            _click(*PANELS["status"][2])
            complete = rf"Script {panel_id}, offset [^:]+: \[[0-9a-fA-F]+\] o6_stopObjectCode\(\)"
            wait_for(offset, lambda seen: bool(re.search(complete, seen)), 16, label)
        wait_for(offset, lambda seen: "DEBUG: AS_CALIBRATION_DONE" in seen, 2, "calibration-result")
        return {"first": 41, "second": 17}

    observed = run(linked, output / "observed", project, service_observer=witness,
                   service_check_only=True, engine_debug=9)
    ref = run(linked, output / "reference", project)
    assert observed["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "named-result.json").write_text(json.dumps({**observed["service_observation"],
                                                          "both_endings_passed": True,
                                                          "checkpoint_unchanged": True}, indent=2) + "\n")


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
