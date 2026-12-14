"""A room-coordinate actor hit becomes a normal boolean-valued game variable."""
import unittest

from adventure_studio.scumm_actor_point_query import ACTOR_AT_POINT_KIND, ANY_ACTOR, SampleActorAtPoint
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_room_exit_inline import source_for


class ActorAtPointTest(unittest.TestCase):
    def test_existing_actor_and_empty_point_have_normal_form_and_native_query(self):
        from test_global_puzzle_routine import authored_diagnosis
        story, raw, _ = authored_diagnosis()
        doc = parse_document(raw)
        actor = next(a.id for a in doc.actors if a.room == "Service")
        for selected, comparison in ((actor, f"== {actor}"), (ANY_ACTOR, "!= 0")):
            with self.subTest(selected=selected):
                action = append_sequence_step(raw, "Service", "StatusPanel", "Close", ACTOR_AT_POINT_KIND,
                                              selected, None, "var:IsPresent", None, 36, 90)
                _, restored = parse_studio_project(canonical_studio_project(story, action))
                parsed = parse_document(restored)
                sequence = next(item for item in parsed.interaction_sequences
                                if (item.room, item.hotspot_id, item.verb) == ("Service", "StatusPanel", "Close"))
                self.assertEqual(sequence.steps[-1], SampleActorAtPoint("IsPresent", 36, 90, selected))
                self.assertEqual(sequence_step_fields(restored, "Service|StatusPanel|Close", len(sequence.steps)-1)[:7],
                                 (ACTOR_AT_POINT_KIND, selected, None, "var:IsPresent", None, 36, 90))
                self.assertIn(f"ASGameVar_IsPresent = (getActorAt(36,90) {comparison});",
                              source_for(parsed, "Service"))
        with self.assertRaisesRegex(ValueError, "innerhalb des Raums"):
            append_sequence_step(raw, "Service", "StatusPanel", "Close", ACTOR_AT_POINT_KIND,
                                 actor, None, "var:IsPresent", None, -8, 90)
