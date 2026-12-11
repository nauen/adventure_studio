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
from station_live_cue_condition_fixture import CUE, NEEDED, PANEL, REACHED, ROOM, seed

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

    def markers():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_BRANCH_[A-Z]+)", log.read_text(errors="replace"))

    def pull_until(wanted, rejected=()):
        previous = len(markers())
        limit = time.monotonic() + 10
        while time.monotonic() < limit:
            press("Pull")
            time.sleep(.24)
            names = markers()[previous:]
            assert not set(names).intersection(rejected), names
            if MARK + wanted in names:
                return
        raise AssertionError((wanted, markers()))

    press("Open")
    pull_until("YESWAIT", (MARK + "NOWAIT", MARK + "YESDONE"))
    pull_until("YESDONE", (MARK + "NOWAIT", MARK + "NODONE"))

    press("Open")
    press("Close")
    pull_until("NOWAIT", (MARK + "YESWAIT", MARK + "NODONE"))
    pull_until("NODONE", (MARK + "YESWAIT", MARK + "YESDONE"))

    press("Open")
    pull_until("YESWAIT", (MARK + "NOWAIT", MARK + "YESDONE"))
    before_stop = len(markers())
    press("LookAt")
    time.sleep(3.5)
    assert MARK + "STOP" in markers()[before_stop:]
    after_stop = len(markers())
    pull_until("YESWAIT", (MARK + "YESDONE", MARK + "NODONE"))
    assert markers()[after_stop:] == [MARK + "YESWAIT"]
    return {"true_arm_then_tail": True, "false_arm_then_tail": True, "stop_prevented_tail": True,
            "markers": markers()}
