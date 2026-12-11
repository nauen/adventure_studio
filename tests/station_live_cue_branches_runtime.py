"""Normal Station test actions for observing one selected arm and its continuation."""
from dataclasses import replace
import re
import time

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_sequences import (
    ROOM_CUE_STOP, append_sequence_step, duplicate_sequence_variant,
    replace_sequence_step, sequence_choices, set_sequence_condition,
)
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_cue_condition_fixture import CHANGED, CUE, NEEDED, PANEL, REACHED, ROOM, START, seed

MARK = "AS_BRANCH_"


def seed_branch_observers():
    story, raw = seed()
    document = parse_document(raw)
    [cue] = [candidate for candidate in document.room_cues if candidate.label == CUE]
    # Replace the earlier guard-only diagnostic; keep all reference interactions.
    raw = canonical_json(replace(document, interaction_sequences=tuple(
        s for s in document.interaction_sequences if (s.room, s.hotspot_id, s.verb) != (ROOM, PANEL, "Pull"))))
    key = f"{ROOM}|{PANEL}|Pull"
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=MARK + "YESWAIT")
    raw = set_sequence_condition(raw, key, "var:" + NEEDED, 3,
                                 second_target="var:" + REACHED, second_value=0)

    def locate(current, arm, tail):
        prefix = f"{key}|var:{NEEDED}|{arm}|"
        refs = [ref for _, ref in sequence_choices(current)
                if ref.startswith(prefix) and f"|var:{REACHED}|==|{tail}|" in ref + "|"]
        [ref] = refs
        return ref

    origin = locate(raw, 3, 0)
    for arm, tail, marker in ((3, 1, "YESDONE"), (4, 0, "NOWAIT"), (4, 1, "NODONE")):
        raw = duplicate_sequence_variant(raw, origin, "var:" + NEEDED, arm,
                                         second_target="var:" + REACHED, second_value=tail)
        raw = replace_sequence_step(raw, locate(raw, arm, tail), 0, DEBUG_CHECKPOINT_KIND,
                                    None, None, None, None, None, None, "S", MARK + marker)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_CUE_STOP,
                               None, None, cue.id, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=MARK + "STOP")
    return story, raw


def observe_branch_completion(folder, process):
    log = folder / "scummvm.log"

    def press(verb):
        click(VERBS[verb])
        time.sleep(.15)
        click(PANELS["status"][2])

    def debug_marks():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_(?:BRANCH|CUE_CONDITION)_[A-Z]+)", log.read_text(errors="replace"))

    def markers():
        return [mark for mark in debug_marks() if mark.startswith(MARK)]

    def confirm_input(verb, wanted):
        previous = len(debug_marks())
        press(verb)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if wanted in debug_marks()[previous:]:
                return
            time.sleep(.08)
        raise AssertionError(f"{verb} did not reach the native marker {wanted}: {debug_marks()}")

    def pull_until(wanted, rejected=()):
        previous = len(markers())
        limit = time.monotonic() + 10
        while time.monotonic() < limit:
            press("Pull")
            # Give the selected verb time to execute before another input
            # can replace a pending native walk-to-object interaction.
            wait = time.monotonic() + 1.1
            while time.monotonic() < wait:
                names = markers()[previous:]
                assert not set(names).intersection(rejected), names
                if MARK + wanted in names:
                    return
                time.sleep(.08)
        raise AssertionError((wanted, markers()))

    confirm_input("Open", START)
    time.sleep(2.85)
    pull_until("YESWAIT", (MARK + "NOWAIT", MARK + "YESDONE"))
    pull_until("YESDONE", (MARK + "NOWAIT", MARK + "NODONE"))

    confirm_input("Open", START)
    confirm_input("Close", CHANGED)
    time.sleep(2.85)
    pull_until("NOWAIT", (MARK + "YESWAIT", MARK + "NODONE"))
    pull_until("NODONE", (MARK + "YESWAIT", MARK + "YESDONE"))

    confirm_input("Open", START)
    time.sleep(2.85)
    pull_until("YESWAIT", (MARK + "NOWAIT", MARK + "YESDONE"))
    confirm_input("LookAt", MARK + "STOP")
    time.sleep(3.5)
    after_stop = len(markers())
    pull_until("YESWAIT", (MARK + "YESDONE", MARK + "NODONE"))
    assert markers()[after_stop:] == [MARK + "YESWAIT"]
    return {"true_arm_then_tail": True, "false_arm_then_tail": True, "stop_prevented_tail": True,
            "markers": markers()}
