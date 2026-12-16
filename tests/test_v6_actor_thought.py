"""Actor thoughts are anchored text, not voiced lines with the volume turned down."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_native_actor_talk_behavior import ACTOR, ROOM, fixture

THOUGHT = "Gedanken einer Figur anzeigen"
KEY = f"{ROOM}|Door|Pull"


class V6ActorThought(TestCase):
    def test_roundtrip_named_and_player_thought_then_normal_speech(self):
        story, raw, _ = fixture()
        lines = [(THOUGHT, ACTOR, 'A "quiet" thought.'), (THOUGHT, None, "I know what to do."),
                 ("Gesprochene Zeile", ACTOR, "Please wait here.")]
        for label, actor, line in lines:
            raw = append_sequence_step(raw, ROOM, "Door", "Pull", label, actor, None, None, None,
                                       subtitle=line)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        for index, (label, actor, line) in enumerate(lines):
            fields = sequence_step_fields(reopened, KEY, index)
            self.assertEqual((fields[0], fields[1], fields[8]), (label, actor, line))
        doc = parse_document(reopened)
        room = next(r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn(f"actorPrintBegin({ACTOR});", emitted)
        self.assertIn("egoPrintBegin();", emitted)
        self.assertIn('actorPrint("A \\"quiet\\" thought.");', emitted)
        self.assertEqual(emitted.count("actorPrintOverhead();"), 2)
        self.assertEqual(emitted.count("actorPrintMumble();"), 2)
        self.assertNotIn("actorPrintEnd();", emitted)
        self.assertIn(f'actorSay({ACTOR},"Please wait here.");', emitted)
