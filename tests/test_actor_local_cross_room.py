from unittest import TestCase

from adventure_studio.scumm_actor_local_value import ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_remote_actor_value_scenario import DESTINATION, PANEL, READBACK, REMOTE, ROOM, WRITTEN, seed


class ActorLocalCrossRoomTest(TestCase):
    def test_existing_form_roundtrips_and_emits_remote_actor_read_and_write(self):
        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_VALUE_SET_KIND, REMOTE, None, None, WRITTEN, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", ACTOR_VALUE_READ_KIND, REMOTE, None, "var:" + READBACK, None, 1)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertEqual(next(a.room for a in doc.actors if a.id == REMOTE), DESTINATION)
        for verb, kind in (("Open", ACTOR_VALUE_SET_KIND), ("Pull", ACTOR_VALUE_READ_KIND)):
            form = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|{verb}", 0)
            self.assertEqual((form[0], form[1], form[5]), (kind, REMOTE, 1))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"setCurrentActor({REMOTE}); setActorAnimVar(0,{WRITTEN}); setCurrentActor(VAR_EGO);", emitted)
        self.assertIn(f"ASGameVar_{READBACK} = getActorAnimVar({REMOTE},0);", emitted)
        self.assertNotIn(f"getActorRoom({REMOTE}) == VAR_ROOM", emitted)

    def test_unknown_actor_remains_rejected(self):
        _, raw = seed()
        with self.assertRaisesRegex(ValueError, "Figur"):
            append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_VALUE_SET_KIND, "UnknownActor", None, None, WRITTEN, 1)
