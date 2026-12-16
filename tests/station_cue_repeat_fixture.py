"""Normal Station cue and puzzle assertions, before selecting repetition in Studio."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

LABEL, ROOM, PANEL = "Warnleuchte prüfen", "Service", "StatusPanel"
COUNT, STOPPED = "WarningPasses", "WarningStopped"
DONE, ABORT = "AS_REPEAT_DONE", "AS_REPEAT_ABORT"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, LABEL)
    for operation, details in (
        ("Spielvariable ändern", {"target_id": "var:" + COUNT, "amount": 1}),
        ("Raumfarbe setzen", {"amount": 9, "subtitle": "#55cd9e"}),
        ("Warten", {"amount": 1}),
        ("Raumfarbe setzen", {"amount": 9, "subtitle": "#27313e"}),
    ):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=operation, **details)
    for operation, details in (
        ("Spielvariable ändern", {"target_id": "var:" + STOPPED, "amount": 1}),
        ("Raumfarbe setzen", {"amount": 9, "subtitle": "#27313e"}),
    ):
        raw = edit_room_cue_action(raw, ROOM, cue, "on_cancel", "append", kind=operation, **details)
    for variable in (COUNT, STOPPED):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:" + variable, 0)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ROOM_CUE_STOP, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=DONE)
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:" + COUNT, 3,
                                 second_target="var:" + STOPPED, second_value=0)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=ABORT)
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + STOPPED, 1,
                                 second_target="var:" + COUNT, second_value=3, second_operator="<")
    return story, raw


def observe(folder, process):
    log = folder / "scummvm.log"

    def press(verb):
        click((310, 534) if verb == "LookAt" else VERBS[verb])
        click(PANELS["status"][2])

    def markers():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_REPEAT_[A-Z]+)", log.read_text(errors="replace"))

    def wait_for(expected):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            seen = markers()
            if seen == expected:
                return
            time.sleep(.10)
        raise AssertionError((expected, markers()))

    press("Open")
    time.sleep(4.0)
    press("Pull")
    wait_for([DONE])

    press("Open")
    time.sleep(.40)
    press("Close")
    time.sleep(3.2)
    press("LookAt")
    wait_for([DONE, ABORT])
    # A later scene should still be able to start and finish a fresh run.
    press("Open")
    time.sleep(4.0)
    press("Pull")
    wait_for([DONE, ABORT, DONE])
    return {"guard_markers": markers(), "iterations": 3, "stop_once_and_no_overrun": True}
