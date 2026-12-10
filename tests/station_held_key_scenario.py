"""Existing Station 7 responses that distinguish a held key from its release."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import DelayStep, InteractionSequence, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VALUE = "StationHeldA"
KEY = "A (groß)"
POSITION = (110, 56)
MESSAGES = {0: "TASTE LOSGELASSEN", 1: "TASTE GEHALTEN"}


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    assert not any((item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "LookAt")
                   and not item.story_generated for item in doc.interaction_sequences)
    choices = tuple(InteractionSequence(
        ROOM, PANEL, "LookAt", (RoomNoticeStep(message, *POSITION),),
        condition_variable=VALUE, condition_state=state,
    ) for state, message in MESSAGES.items())
    # Start with a short, ordinary interaction the author can extend. The
    # later sample runs after the click, not while key repeat competes with it.
    open_for_sample = InteractionSequence(ROOM, PANEL, "Open", (DelayStep(3),))
    raw = canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, *choices, open_for_sample)))
    parse_document(raw)
    return story, raw
