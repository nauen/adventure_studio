"""Station 7 fixture with a second script that ticks each scheduler update."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VAR = "FramePulse"
VALUES = (("Open", 1), ("Pull", 13))
POS = (100, 54)


def fixture(*, pulse_kind="Spielbilder warten"):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Spielbildzähler", continue_during_scene=True)
    for _ in range(18):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=pulse_kind, amount=1)
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                  kind="Spielvariable ändern", target_id="var:" + VAR, amount=1)
    for verb, _ in VALUES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:" + VAR, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_STOP, None, None, cue, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   "var:" + VAR, "", None, None, *POS, subtitle="Updates: ")
    return story, raw
