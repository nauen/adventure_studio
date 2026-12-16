"""Lighthouse cutscene with one interpolated slot and an untouched control."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_palette_transition import RoomPaletteTransition, palette_transition_frames
from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
from adventure_studio.scumm_room_palette_sets import RoomPaletteSet
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_lighthouse import EXAMPLE, author_project

ROOM, OBJECT, VERB = "Workshop", "Back2", "Pull"
KEY = f"{ROOM}|{OBJECT}|{VERB}"
CAPTION = f"{ROOM} / {OBJECT} / {VERB} [sonst/immer]"
TARGET_NAME = "Abendlicht"
TARGET = (12, 34, 56)
DURATION = 2


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    rooms = tuple(replace(room, palette_sets=(*room.palette_sets,
                   RoomPaletteSet(TARGET_NAME, ((6, TARGET), (1, (232, 175, 39))))))
                  if room.name == ROOM else room for room in doc.rooms)
    raw = canonical_json(replace(doc, rooms=rooms))
    for title, target, amount in (("Raumpalette wechseln", "palette:" + TARGET_NAME, None),
                                  ("Warten", None, 3), ("Raumpalette wechseln", "palette:", None),
                                  ("Warten", None, 3)):
        raw = append_sequence_step(raw, ROOM, OBJECT, VERB, title, None, None, target, amount)
    raw = set_sequence_skippable(raw, KEY, True)
    frames = palette_transition_frames(DURATION)
    expected = (RoomPaletteTransition(TARGET_NAME, 6, 6, frames), DelayStep(3),
                RoomPaletteTransition(None, 6, 6, frames), DelayStep(3))
    return story, raw, expected
