"""Station alarm rehearsal: authored repeating behavior, stop and a live exit."""
import re
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    COPY_GAME_VALUE_KIND, ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_cue_repeat_fixture import COUNT, LABEL, PANEL, ROOM, STOPPED

FLAG, SNAPSHOT = "WarningRun", "WarningSnapshot"
REACHED, FINISHED, MANUAL = "AS_CONTINUOUS_REACHED", "AS_CONTINUOUS_FINISHED", "AS_CONTINUOUS_MANUAL"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, LABEL)
    for operation, details in (
        ("Ablauf nur fortsetzen, wenn", {"target_id": "var:" + FLAG, "amount": 1, "comparison": "=="}),
        ("Spielvariable ändern", {"target_id": "var:" + COUNT, "amount": 1}),
        ("Warten", {"amount": 1}),
    ):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=operation, **details)
    raw = edit_room_cue_action(raw, ROOM, cue, "on_cancel", "append", kind="Spielvariable ändern",
                               target_id="var:" + STOPPED, amount=1)

    def append(project, verb, kind, actor=None, target=None, number=None, text=None):
        return append_sequence_step(project, ROOM, PANEL, verb, kind,
                                    actor, None, target, number, subtitle=text)

    for name, value in ((COUNT, 0), (STOPPED, 0), (SNAPSHOT, 0), (FLAG, 1)):
        raw = append(raw, "Open", "Spielvariable setzen", target="var:" + name, number=value)
    raw = append(raw, "Open", ROOM_CUE_START, target=cue)
    raw = append(raw, "Pull", COPY_GAME_VALUE_KIND, actor="var:" + COUNT, target="var:" + SNAPSHOT)
    raw = append(raw, "Pull", "Spielvariable setzen", target="var:" + FLAG, number=0)
    raw = append(raw, "Pull", DEBUG_CHECKPOINT_KIND, text=REACHED)
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:" + COUNT, 4, ">=")
    raw = append(raw, "Close", COPY_GAME_VALUE_KIND, actor="var:" + COUNT, target="var:" + SNAPSHOT)
    raw = append(raw, "Close", ROOM_CUE_STOP, target=cue)
    for stops, marker in ((0, FINISHED), (1, MANUAL)):
        raw = append(raw, "LookAt", DEBUG_CHECKPOINT_KIND, text=marker)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + STOPPED, stops,
                                     second_target="var:" + COUNT, second_value="var:" + SNAPSHOT)
    return story, raw


def observe(folder, process):
    log = folder / "scummvm.log"

    def press(verb):
        click((310, 534) if verb == "LookAt" else VERBS[verb])
        click(PANELS["status"][2])

    def markers():
        assert process.poll() is None
        return re.findall(r"DEBUG: (AS_CONTINUOUS_[A-Z]+)", log.read_text(errors="replace"))

    def wait_for(expected):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            if markers() == expected:
                return
            time.sleep(.10)
        raise AssertionError((expected, markers()))

    press("Open")
    time.sleep(5.5)
    press("Pull")
    wait_for([REACHED])
    time.sleep(3.2)
    press("LookAt")
    wait_for([REACHED, FINISHED])

    press("Open")
    time.sleep(2.2)
    press("Close")
    time.sleep(3.2)
    press("LookAt")
    wait_for([REACHED, FINISHED, MANUAL])
    return {"guard_markers": markers(), "at_least_four_iterations": True,
            "live_exit_kept_snapshot": True, "manual_stop_once_and_no_overrun": True}
