"""A native palette query must follow an authored swap, not the saved palette."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import InteractionSequence, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
QUERY = "LivePaletteMatch"
TARGET, CONTROL = "#fc04fc", "#1a284a"
INDICES = (5, 9)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    room = next(r for r in doc.rooms if r.name == ROOM)
    exact = (252, 4, 252)
    assert len(room.palette) > max(INDICES)
    assert all(tuple(c & ~3 for c in color) != exact for color in room.palette), "Choose a unique native match class"
    for verb, here, there in (("Open", *INDICES), ("Close", *INDICES[::-1])):
        for index, rgb in ((there, CONTROL), (here, TARGET)):
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None,
                                       index, subtitle=rgb)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen", None, None,
                                   "var:" + QUERY, 999)
    doc = parse_document(raw)
    assert not any((s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "LookAt") and not s.story_generated
                   for s in doc.interaction_sequences)
    labels = ((INDICES[0], "FARBE AN PLATZ FUENF"), (INDICES[1], "JETZT AN PLATZ NEUN"))
    notice = tuple(InteractionSequence(ROOM, PANEL, "LookAt", (RoomNoticeStep(label, 115, 55),),
                                       condition_variable=QUERY, condition_state=index)
                   for index, label in labels)
    raw = canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, *notice)))
    parse_document(raw)
    return story, raw
