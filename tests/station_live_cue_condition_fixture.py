"""A running cue checks live pressure and does not stop concurrent work."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, duplicate_sequence_variant,
    edit_room_cue_action, replace_sequence_step, save_room_cue, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

ROOM, PANEL = "Service", "StatusPanel"
CUE, OTHER = "Druckprüfung", "Unabhängige Messung"
CURRENT, NEEDED = "LivePressure", "RequiredPressure"
REACHED, OTHER_DONE = "LiveCueReached", "OtherCueCompleted"
START, CHANGED, YES, NO = ("AS_CUE_CONDITION_" + name for name in ("START", "CHANGED", "PASS", "STOP"))


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, CUE)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=3)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:" + REACHED, amount=0)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:" + REACHED, amount=1)
    raw, other = save_room_cue(raw, ROOM, None, OTHER)
    raw = edit_room_cue_action(raw, ROOM, other, "steps", "append", kind="Warten", amount=4)
    raw = edit_room_cue_action(raw, ROOM, other, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:" + OTHER_DONE, amount=1)
    for name, value in ((CURRENT, 1), (NEEDED, 1), (REACHED, 0), (OTHER_DONE, 0)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:" + name, value)
    for cue_id in (cue, other):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, cue_id, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=START)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Spielvariable setzen",
                               None, None, "var:" + CURRENT, 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=CHANGED)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=YES)
    key = f"{ROOM}|{PANEL}|Pull"
    raw = set_sequence_condition(raw, key, "var:" + REACHED, 1,
                                 second_target="var:" + OTHER_DONE, second_value=1)
    [yes] = [ref for _, ref in sequence_choices(raw) if ref.startswith(key + "|var:" + REACHED + "|1")]
    raw = duplicate_sequence_variant(raw, yes, "var:" + REACHED, 0,
                                     second_target="var:" + OTHER_DONE, second_value=1)
    [no] = [ref for _, ref in sequence_choices(raw) if ref.startswith(key + "|var:" + REACHED + "|0")]
    raw = replace_sequence_step(raw, no, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None,
                                None, None, "S", NO)
    return story, raw


def observe(folder, process):
    log = folder / "scummvm.log"

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])

    def markers():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_CUE_CONDITION_[A-Z]+)", log.read_text(errors="replace"))

    def wait_for(expected):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            seen = markers()
            if seen == expected:
                return
            assert seen == expected[:len(seen)], (expected, seen)
            time.sleep(.10)
        raise AssertionError((expected, markers()))

    press("Open")
    wait_for([START])
    time.sleep(4.5)
    press("Pull")
    wait_for([START, YES])

    press("Open")
    wait_for([START, YES, START])
    press("Close")
    wait_for([START, YES, START, CHANGED])
    time.sleep(4.5)
    press("Pull")
    wait_for([START, YES, START, CHANGED, NO])
    return {"guard_markers": markers(), "continued_when_true": True, "stopped_when_live_value_changed": True,
            "independent_cue_completed_twice": True}
