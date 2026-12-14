"""Probe native action and object-name substitutions; not Studio authoring evidence."""
from dataclasses import replace
from functools import partial
from pathlib import Path
import json
import sys

from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio import scumm_toolchain
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from station_live_state_notice_scenario import PANEL, POSITION, ROOM, VARIABLE, seed as base_seed

ACTION = "NoticeAction"
OBJECT = "NoticeObject"
SENTINEL = "ASRuntimeNameWitness"
CASES = (
    ("Open", "relay", 37, 4, "Relay"),
    ("Close", "console", -2, 7, "Console"),
)


def fixture():
    _, raw = base_seed()
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        item for item in doc.interaction_sequences if
        (item.room, item.hotspot_id) != (ROOM, PANEL) or item.verb not in ("LookAt", "Pull"))))
    for control, _, pressure, verb, label in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, control, "Spielvariable setzen",
                                   None, None, "var:" + ACTION, verb)
        raw = append_sequence_step(raw, ROOM, PANEL, control, "Objekt umbenennen",
                                   None, None, PANEL, None, subtitle=label)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND,
                                   None, None, None, None, *POSITION, subtitle=f"{control}: {label}")
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + VARIABLE, pressure)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen",
                               None, None, "var:" + OBJECT, 0)
    return append_sequence_step(raw, ROOM, PANEL, "Pull", ROOM_NOTICE_KIND,
                                None, None, None, None, *POSITION, subtitle=SENTINEL)


def patch(source):
    assignment = f"ASGameVar_{OBJECT} = 0;"
    assert source.count(assignment) == source.count(SENTINEL) == 1
    assert source.index(assignment) < source.index(SENTINEL)
    # The placeholders expand through real engine lookup from variable slots.
    # This source-only instrumentation must not appear in the ordinary export.
    source = source.replace(assignment, f"ASGameVar_{OBJECT} = {PANEL};")
    return source.replace(SENTINEL, f"%v{{ASGameVar_{ACTION}}}: %n{{ASGameVar_{OBJECT}}}")


def run(upstream, output):
    from adventure_studio.scumm_station_probe import run as play_station
    from replay_station_v6_live_state_notice import observe_live_state_notice

    raw = fixture()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw)
    export_document(parse_document(raw), build / "resources")
    from unittest.mock import patch as override
    from adventure_studio.scumm_bootstrap import inject_interaction_sequences

    def render(source, room, *args, **kwargs):
        rendered = inject_interaction_sequences(source, room, *args, **kwargs)
        return patch(rendered) if room == ROOM else rendered

    with override.object(scumm_toolchain, "inject_interaction_sequences", render):
        linked = scumm_toolchain.compile_story_game(build, upstream, output / "linked")
    observed = play_station(linked, output / "observed", build / "project.json", service_check_only=True,
                            service_observer=partial(observe_live_state_notice,
                                                     cases=tuple((verb, name) for verb, name, *_ in CASES)))
    assert observed["service_check_passed"]
    signals = observed["service_observation"]
    (output / "runtime-name-witness.json").write_text(json.dumps({
        "source_probe_only": True,
        **{label + "_matches_literal": signals[label + "_matches_literal"]
           for _, label, *_ in CASES},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
