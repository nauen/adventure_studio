"""A visible acceptance marker for three different classic walkbox queries."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import InteractionSequence, canonical_json, parse_document
from adventure_studio.scumm_room_box_queries import RoomBoxQueryKind as Kind
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
NOTICE = "LAUFBEREICH GEPRUEFT"
EXPECTED_READINGS = (
    (Kind.CONTAINS, (30, 90), 1, "BoxInside", 1),
    (Kind.CONTAINS, (8, 90), 1, "BoxEdge", 1),
    (Kind.CONTAINS, (0, 90), 1, "BoxOutside", 0),
    (Kind.FIND, (30, 90), None, "FoundBox", 1),
    (Kind.FIND, (0, 90), None, "MissingBox", -1),
    (Kind.ATTRIBUTES, None, 1, "BoxFlags", 0),
)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    room = next(item for item in doc.rooms if item.name == ROOM)
    box, = room.walkboxes
    assert box.corners == ((8, 75), (311, 75), (311, 144), (8, 144)) and box.flags == 0
    assert not any((item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "LookAt")
                   and not item.story_generated for item in doc.interaction_sequences)
    _, _, _, first, first_value = EXPECTED_READINGS[0]
    _, _, _, second, second_value = EXPECTED_READINGS[1]
    result = InteractionSequence(ROOM, PANEL, "LookAt", (RoomNoticeStep(NOTICE, 110, 56),),
                                 condition_variable=first, condition_state=first_value,
                                 condition_second_target="var:" + second, condition_second_value=second_value,
                                 condition_join="and",
                                 additional_conditions=tuple(("and", "var:" + name, "==", value)
                                                             for _, _, _, name, value in EXPECTED_READINGS[2:]))
    raw = canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, result)))
    parse_document(raw)  # Only the later queries are authored in the Browser test.
    return story, raw
