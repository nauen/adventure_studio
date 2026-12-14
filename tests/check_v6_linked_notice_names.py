"""Verify the real linker output before testing the ordinary visual editor."""
from dataclasses import replace
from functools import partial
import json
from pathlib import Path
import sys

from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_room_notice import NoticePart, ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from check_v6_notice_runtime_names import CASES, PANEL, POSITION, ROOM, VARIABLE, base_seed
from replay_station_v6_live_state_notice import observe_live_state_notice


def fixture():
    _, raw = base_seed()
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        item for item in doc.interaction_sequences if
        (item.room, item.hotspot_id) != (ROOM, PANEL) or item.verb not in ("LookAt", "Pull"))))
    for control, _, pressure, _, label in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, control, "Objekt umbenennen",
                                   None, None, PANEL, None, subtitle=label)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND,
                                   None, None, None, None, *POSITION, subtitle=f"{control}: {label}")
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + VARIABLE, pressure)
        parts = (NoticePart("verb-name", control), NoticePart("text", ": "), NoticePart("object-name", PANEL))
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", ROOM_NOTICE_KIND,
                                   None, None, None, None, *POSITION, subtitle=parts)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:" + VARIABLE, pressure)
    return raw


def run(upstream, output):
    raw = fixture()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw)
    export_document(parse_document(raw), build / "resources")
    linked = compile_story_game(build, upstream, output / "linked")
    observed = play_station(linked, output / "observed", build / "project.json", service_check_only=True,
                            service_observer=partial(observe_live_state_notice,
                                                     cases=tuple((verb, name) for verb, name, *_ in CASES)))
    assert observed["service_check_passed"]
    signals = observed["service_observation"]
    (output / "runtime-name-witness.json").write_text(json.dumps({
        "linked_unmodified_source": True, "browser_authored": False,
        **{label + "_matches_literal": signals[label + "_matches_literal"]
           for _, label, *_ in CASES},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
