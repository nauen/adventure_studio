"""Station input/observation for each authored case without changing the export."""
from dataclasses import replace
import re
import time

from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step,
    sequence_choices, set_sequence_condition,
)
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_cue_condition_fixture import CHANGED, CUE, CURRENT, NEEDED, PANEL, REACHED, ROOM, START, seed

MARK = "AS_CASE_"
LEAD = 5


def seed_case_observers():
    story, raw = seed()
    document = parse_document(raw)
    cues = tuple(replace(cue, steps=(DelayStep(LEAD), *cue.steps[1:]))
                 if (cue.room, cue.label) == (ROOM, CUE) else cue for cue in document.room_cues)
    raw = canonical_json(replace(document, room_cues=cues, interaction_sequences=tuple(
        s for s in document.interaction_sequences if (s.room, s.hotspot_id, s.verb) != (ROOM, PANEL, "Pull"))))
    key = f"{ROOM}|{PANEL}|Pull"
    raw = replace_sequence_step(raw, f"{ROOM}|{PANEL}|Close", 0, "Spielvariable ändern",
                                None, None, "var:" + CURRENT, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=MARK + "ONEWAIT")
    raw = set_sequence_condition(raw, key, "var:" + NEEDED, 3,
                                 second_target="var:" + REACHED, second_value=0)

    def locate(variant, value, tail):
        prefix = f"{key}|var:{NEEDED}|{value}|"
        ref, = (ref for _, ref in sequence_choices(variant)
                if ref.startswith(prefix) and f"|var:{REACHED}|==|{tail}|" in ref + "|")
        return ref

    origin = locate(raw, 3, 0)
    for value, tail, marker in ((3, 1, "ONEDONE"), (4, 0, "TWOWAIT"), (4, 1, "TWODONE"),
                                (1, 1, "EMPTYDONE"), (5, 0, "ELSEWAIT"), (5, 1, "ELSEDONE")):
        raw = duplicate_sequence_variant(raw, origin, "var:" + NEEDED, value,
                                         second_target="var:" + REACHED, second_value=tail)
        raw = replace_sequence_step(raw, locate(raw, value, tail), 0, DEBUG_CHECKPOINT_KIND,
                                    None, None, None, None, None, None, "S", MARK + marker)
    return story, raw


def observe_cases(folder, process):
    log = folder / "scummvm.log"

    def press(verb):
        click(VERBS[verb])
        time.sleep(.15)
        click(PANELS["status"][2])

    def markers():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_(?:CASE|CUE_CONDITION)_[A-Z]+)", log.read_text(errors="replace"))

    def drive(verb, wanted, *, repeat=False):
        before = len(markers())
        until = time.monotonic() + 10
        press(verb)
        while time.monotonic() < until:
            wait = time.monotonic() + 1.15
            while time.monotonic() < wait:
                seen = markers()[before:]
                if wanted in seen:
                    assert set(seen) == {wanted}, (verb, wanted, seen)
                    return
                assert not [m for m in seen if m.startswith(MARK) and m != wanted], (verb, wanted, seen)
                time.sleep(.09)
            if repeat:
                press(verb)
        raise AssertionError((verb, wanted, markers()[before:]))

    observed = {}
    for changes, name, waiting in ((0, "ONE", True), (1, "TWO", True),
                                   (2, "EMPTY", False), (3, "ELSE", True)):
        drive("Open", START)
        start = time.monotonic()
        for _ in range(changes):
            drive("Close", CHANGED)
        assert time.monotonic() - start < LEAD - .1, "Selector changes arrived after the selection point"
        time.sleep(max(0, LEAD - .1 - (time.monotonic() - start)))
        if waiting:
            drive("Pull", MARK + name + "WAIT", repeat=True)
            # While waiting for the common tail, repeated observations of
            # the already selected case are allowed, never another arm.
            time.sleep(3.2)
        drive("Pull", MARK + name + "DONE", repeat=True)
        observed[name.lower()] = True
    return {"selected_cases": observed, "markers": markers()}
