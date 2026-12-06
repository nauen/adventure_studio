"""A normal Station 7 project prepared for a separately authored cue wait."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

ROOM = "Service"
PANEL = "StatusPanel"
WARNING = "Warnsignal"
RELAY = "Relais"
WARNING_SECONDS = 3
RELAY_SECONDS = 8
WARNING_FINISHED = "#8ab243"
RELAY_FINISHED = "#be843b"
NEUTRAL = "#27313e"
CONTINUED = "#30faf0"


def input_project(warning_seconds=WARNING_SECONDS, *, fixed_delay=False):
    """Prepare distinct visible completions; no wait is pre-authored."""
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, warning_id = save_room_cue(raw, ROOM, None, WARNING)
    raw, relay_id = save_room_cue(raw, ROOM, None, RELAY)
    for cue, seconds, color in ((warning_id, warning_seconds, WARNING_FINISHED),
                                (relay_id, RELAY_SECONDS, RELAY_FINISHED)):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=seconds)
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                   kind="Raumfarbe setzen", amount=9, subtitle=color)
    for cue in (warning_id, relay_id):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, cue, None)
    # The author will choose Warnsignal and append a separate continuation.
    for verb in ("Pull", "Close"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle=NEUTRAL)
        if fixed_delay:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten",
                                       None, None, None, 1)
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                       None, None, None, 9, subtitle=CONTINUED)
    return canonical_studio_project(story, raw)
