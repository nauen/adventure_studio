"""One fictional remote actor, never in the room where the player reads and writes."""

from dataclasses import replace

from adventure_studio.scumm_project import ActorAsset, InteractionSequence, SetGameVariableStep, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from station_actor_local_value_scenario import PANEL, ROOM, seed as station

REMOTE = "RemoteEngineer"
REMOTE_LABEL = "Techniker Leitstand"
DESTINATION = "Control"
READBACK = "RemoteEngineerValue"
WRITTEN = -513


def seed():
    story, raw = station()
    doc = parse_document(raw)
    # Keep both existing Station actors and endings entirely unchanged.
    technician = next(a for a in doc.actors if a.id == "SpeakerTechnician")
    assert ROOM != DESTINATION and any(r.name == DESTINATION for r in doc.rooms)
    extra = ActorAsset(REMOTE, technician.costume, DESTINATION, 36, 100, display_name=REMOTE_LABEL)
    # Replace only the authored test-only observations from the earlier seed.
    sequences = tuple(s for s in doc.interaction_sequences if
                      (s.room, s.hotspot_id, s.verb) not in ((ROOM, PANEL, "LookAt"), (ROOM, PANEL, "Close")))
    marker = InteractionSequence(ROOM, PANEL, "LookAt", (RoomNoticeStep("FERNWERT GESETZT", 110, 56),),
                                 condition_variable=READBACK, condition_state=WRITTEN)
    clear = InteractionSequence(ROOM, PANEL, "Close", (SetGameVariableStep(READBACK, 32001),))
    raw = canonical_json(replace(doc, actors=(*doc.actors, extra), interaction_sequences=(*sequences, marker, clear)))
    parse_document(raw)
    return story, raw
