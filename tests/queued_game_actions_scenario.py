"""Reusable Station 7 fixture for waiting on and cancelling real clicks."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_queued_game_actions import QUEUED_GAME_ACTIONS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
QUEUE_WAIT, QUEUE_STOP = "Befehl abwarten", "Befehl zurücknehmen"
WAIT, STOP = (QUEUED_GAME_ACTIONS[key][0] for key in ("wait", "stop"))
ACTIVE, READY = "#be843b", "#8ab243"
FAR_RECT = (140, 26, 150, 34)
FAR_MARKER = (225, 80, 180)
LINKED = "tentacle.000", "tentacle.001", "project.json"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, wait_id = save_room_cue(raw, ROOM, None, QUEUE_WAIT)
    raw, stop_id = save_room_cue(raw, ROOM, None, QUEUE_STOP)
    for cue_id in (wait_id, stop_id):
        for _ in range(2):
            raw = edit_room_cue_action(raw, ROOM, cue_id, "steps", "append", kind="Warten", amount=1)
        raw = edit_room_cue_action(raw, ROOM, cue_id, "steps", "append",
                                   kind="Raumfarbe setzen", amount=9, subtitle=READY)
    room = next(item for item in parse_document(raw).rooms if item.name == ROOM)
    background = room.pixels[30 * room.geometry.room_width + 145]
    for verb, cue_id in (("Close", wait_id), ("Open", stop_id)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Farbfläche im Spiel zeichnen",
                                   None, None, None, background, *FAR_RECT[:2],
                                   rectangle_corner=FAR_RECT[2:])
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None, 9, subtitle=ACTIVE)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue_id, None)
    # Look at the actual far door, rather than calling an object script
    # directly: Road queues this player click and walks there first.
    raw = append_sequence_step(raw, ROOM, "Door2", "LookAt", "Farbfläche im Spiel zeichnen",
                               None, None, None, 7, *FAR_RECT[:2], rectangle_corner=FAR_RECT[2:])
    expected = edit_room_cue_action(raw, ROOM, wait_id, "steps", "replace", 1, kind=WAIT)
    expected = edit_room_cue_action(expected, ROOM, stop_id, "steps", "replace", 1, kind=STOP)
    return story, raw, expected

