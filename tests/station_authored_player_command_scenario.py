"""A fixture for authoring a normal player command without a second player click."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project
from queued_game_actions_scenario import FAR_MARKER, FAR_RECT, PANEL, ROOM

CUE_TITLE = "Osttür ansehen"
CUE_IDENTITY = f"{ROOM}|{PANEL}|Close"
TARGET = "Door2"
PLAYER_VERB = "LookAt"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, CUE_TITLE)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=1)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                               kind="Raumfarbe setzen", amount=9, subtitle="#be843b")
    room = next(item for item in parse_document(raw).rooms if item.name == ROOM)
    background = room.pixels[30 * room.geometry.room_width + 145]
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Farbfläche im Spiel zeichnen",
                               None, None, None, background, *FAR_RECT[:2],
                               rectangle_corner=FAR_RECT[2:])
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, TARGET, PLAYER_VERB, "Farbfläche im Spiel zeichnen",
                               None, None, None, 7, *FAR_RECT[:2], rectangle_corner=FAR_RECT[2:])
    return story, raw, cue
