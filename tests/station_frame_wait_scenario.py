"""Station 7 fixture with a second script that ticks each scheduler update."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    COPY_GAME_VALUE_KIND, GAME_VALUE_GAP_KIND, ROOM_CUE_START, ROOM_CUE_STOP,
    append_sequence_step, duplicate_sequence_variant, edit_room_cue_action, replace_sequence_step, save_room_cue, set_sequence_condition, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
SKIP_PANEL = PANEL
ARM = "FrameProofArmed"
SKIP_KEY = f"{ROOM}|{PANEL}|Push|var:Alarm|0|==|and|var:{ARM}|==|1"
VAR = "FramePulse"
VALUES = (("Open", 1), ("Pull", 13))
POS = (100, 54)
SKIP_TEXT = "ESC committed"
SKIP_VALUE = "FrameEscape"
DELTA = VALUES[1][1] - VALUES[0][1]
PREFIX = "Updates: "


def fixture(*, pulse_kind="Spielbilder warten"):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Spielbildzähler", continue_during_scene=True)
    for _ in range(18):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=pulse_kind, amount=1)
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                  kind="Spielvariable ändern", target_id="var:" + VAR, amount=1)
    for verb, _ in VALUES:
        # Keep the native waits authorable in the regular editor; both
        # placeholders get replaced there by "Spielbilder warten".
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:" + SKIP_VALUE, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:" + VAR, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_STOP, None, None, cue, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, COPY_GAME_VALUE_KIND,
                                   "var:" + VAR, None, "var:Frame" + verb, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen",
                               None, None, "var:" + ARM, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", GAME_VALUE_GAP_KIND,
                               "var:FramePull", "var:FrameOpen", "var:FrameDelta", None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raummeldung anzeigen",
                               "var:FrameDelta", "", None, None, *POS, subtitle=PREFIX)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, *POS, subtitle=PREFIX + str(DELTA))
    raw = duplicate_sequence_variant(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + SKIP_VALUE, 1)
    raw = replace_sequence_step(raw, f"{ROOM}|{PANEL}|LookAt|var:{SKIP_VALUE}|1", 0,
                                "Raummeldung anzeigen", None, None, None, None,
                                *POS, subtitle=SKIP_TEXT)
    raw = append_sequence_step(raw, ROOM, SKIP_PANEL, "Push", "Warten", None, None, None, 1)
    raw = append_sequence_step(raw, ROOM, SKIP_PANEL, "Push", "Spielvariable setzen",
                               None, None, "var:" + SKIP_VALUE, 1)
    # The reference route’s Alarm == 1 acknowledgement stays independent.
    # No test action runs on a normal pre-alarm push until the proof arms it.
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Push", "var:Alarm", 0,
                                 second_target="var:" + ARM, second_value=1)
    raw = set_sequence_skippable(raw, SKIP_KEY, True)
    if pulse_kind == "Spielbilder warten":
        # These unused witness actions are linked to verify full operands,
        # not played for tens of thousands of updates.
        for limit in (32768, 65535):
            raw = append_sequence_step(raw, ROOM, "AlarmPanel", "Close", pulse_kind,
                                       None, None, None, limit)
    return story, raw
