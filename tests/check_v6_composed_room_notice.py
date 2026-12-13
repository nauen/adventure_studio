"""Small programmatic fixture for the native composed-notice contract."""
from dataclasses import replace
from pathlib import Path
import json
import sys

from adventure_studio.scumm_live_caption import CAPTION_SET_KIND
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_room_notice import NoticePart, ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from station_live_state_notice_scenario import PANEL, POSITION, ROOM, VARIABLE, seed as base_seed

CAPTION = "Maintenance"
SECOND = "Battery"
CASES = (("Open", "ready", 37, 84, "Ready"), ("Close", "check", -2, 9, "Check"))
PARTS = (NoticePart("text", "P (100%): "), NoticePart("number", VARIABLE),
         NoticePart("text", "/"), NoticePart("number", SECOND), NoticePart("text", "% "),
         NoticePart("caption", CAPTION))


def seed(composed=True):
    story, raw = base_seed()
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        item for item in doc.interaction_sequences if
        (item.room, item.hotspot_id) != (ROOM, PANEL) or item.verb not in ("LookAt", "Pull"))))
    for control, _, pressure, battery, state in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, control, "Spielvariable setzen",
                                   None, None, "var:" + SECOND, battery)
        raw = append_sequence_step(raw, ROOM, PANEL, control, CAPTION_SET_KIND,
                                   None, None, CAPTION, None, subtitle=state)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND,
                                   None, None, None, None, *POSITION,
                                   subtitle=f"P (100%): {pressure}/{battery}% {state}")
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + VARIABLE, pressure)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 1)
    if not composed:
        return story, raw
    doc = parse_document(raw)
    return story, canonical_json(replace(doc, interaction_sequences=tuple(
        replace(item, steps=(RoomNoticeStep("", *POSITION, parts=PARTS),))
        if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "Pull") else item
        for item in doc.interaction_sequences)))


def run(upstream, output):
    from functools import partial
    from adventure_studio.scumm_station_probe import run as play_station
    from replay_station_v6_live_state_notice import observe_live_state_notice

    _, raw = seed()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw)
    export_document(parse_document(raw), build / "resources")
    game = compile_story_game(build, upstream, output / "linked")
    observed = play_station(game, output / "observed", build / "project.json", service_check_only=True,
                            service_observer=partial(observe_live_state_notice,
                                                     cases=tuple((verb, name) for verb, name, *_ in CASES)))
    ref = play_station(game, output / "reference", build / "project.json")
    assert observed["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "composed-notice.json").write_text(json.dumps({**observed["service_observation"],
                                                          "both_endings_passed": True,
                                                          "checkpoint_unchanged": True}, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
