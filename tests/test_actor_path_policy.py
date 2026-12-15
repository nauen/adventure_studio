"""Path control remains independent of explicit actor size."""
from unittest import TestCase

from adventure_studio.scumm_actor_paths import ACTOR_FOLLOW_PATH_KIND, ACTOR_FREE_PATH_KIND, ActorPathPolicyStep
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from station_queued_turn_author_fixture import FIGURE, PANEL, ROOM
from station_live_caption_scenario import seed


class ActorPathPolicyTest(TestCase):
    def test_roundtrip_normalizes_the_two_choices_and_keeps_escape_order(self):
        _, raw = seed()
        ident = f"{ROOM}|{PANEL}|Open"
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_FREE_PATH_KIND, FIGURE, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Actor laufen lassen", FIGURE, None, None, None,
                                   x=64, y=12)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Auf Actor warten", FIGURE, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_FOLLOW_PATH_KIND, FIGURE, None, None, None)
        raw = set_sequence_skippable(raw, ident, True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        seq, = (seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Open"))
        self.assertEqual(seq.steps[0], ActorPathPolicyStep(FIGURE, False))
        self.assertEqual(seq.steps[3], ActorPathPolicyStep(FIGURE, True))
        self.assertEqual(sequence_step_fields(raw, ident, 0)[:2], (ACTOR_FREE_PATH_KIND, FIGURE))
        self.assertEqual(sequence_step_fields(raw, ident, 3)[:2], (ACTOR_FOLLOW_PATH_KIND, FIGURE))
        room, = (r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        normal, escape = emitted.split("case Open:", 1)[1].split("} override {", 1)
        for part in (normal, escape):
            no_boxes = part.index("setActorIgnoreBoxes();")
            walking = part.index(f"walkActorTo({FIGURE}, 64, 12);")
            boxes = part.index("setActorFollowBoxes();")
            self.assertLess(no_boxes, walking)
            self.assertLess(walking, boxes)
            self.assertNotIn("setActorScale(", part)
            self.assertIn("setCurrentActor(VAR_EGO);", part[no_boxes:walking])

    def test_unknown_actor_and_non_boolean_policy_are_not_silently_accepted(self):
        with self.assertRaises(ValueError):
            ActorPathPolicyStep("Guard", 1)
        _, raw = seed()
        with self.assertRaisesRegex(ValueError, "vorhandene Figur"):
            append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_FREE_PATH_KIND, "UnknownGuard", None, None, None)
