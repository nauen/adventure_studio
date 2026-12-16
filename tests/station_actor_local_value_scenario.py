"""One accepted scene to distinguish actor slots from global readback values."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import InteractionSequence, SetGameVariableStep, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
NOTICE = "FIGURENWERTE STIMMEN"
READBACK = (
    ("SpeakerTechnician", 1, "TechnicianFirstReadback", -513),
    ("SpeakerTechnician", 2, "TechnicianSecondReadback", 42),
    ("SpeakerRobot", 1, "RobotFirstReadback", 0),
)
CLEAR_VALUE = 32767


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    assert {actor for actor, _, _, _ in READBACK} <= {actor.id for actor in doc.actors if actor.room == ROOM}
    reserved = {"LookAt", "Close"}
    assert not any(item.room == ROOM and item.hotspot_id == PANEL and item.verb in reserved and not item.story_generated
                   for item in doc.interaction_sequences)
    _, _, first, first_value = READBACK[0]
    _, _, second, second_value = READBACK[1]
    result = InteractionSequence(ROOM, PANEL, "LookAt", (RoomNoticeStep(NOTICE, 110, 56),),
                                 condition_variable=first, condition_state=first_value,
                                 condition_second_target="var:" + second, condition_second_value=second_value,
                                 condition_join="and",
                                 additional_conditions=tuple(("and", "var:" + name, "==", value)
                                                             for _, _, name, value in READBACK[2:]))
    clear = InteractionSequence(ROOM, PANEL, "Close",
                                tuple(SetGameVariableStep(name, CLEAR_VALUE) for _, _, name, _ in READBACK))
    raw = canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, result, clear)))
    parse_document(raw)
    return story, raw
