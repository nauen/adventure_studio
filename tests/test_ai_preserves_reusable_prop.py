"""Held Phase 4: a valid Story proposal must not break an existing reused prop."""
import json
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.story_ai import preview_ai_response, review_combined_proposal
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import accept_proposal
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from test_reusable_room_prop import KIND, NAME, ROOM, TARGET, station


class AiRoomPropContract(unittest.TestCase):
    def test_removing_the_source_is_not_approvable_but_an_unrelated_edit_is(self):
        story, raw = station()
        placed = append_sequence_step(raw, ROOM, "StatusPanel", "Open", KIND,
                                      None, None, TARGET, None, 112, 80)
        saved = canonical_studio_project(story, placed)
        _, reopened = parse_studio_project(saved)
        removal = preview_ai_response(story, json.dumps({"operations": [
            {"op": "delete", "kind": "placement", "id": NAME},
            {"op": "delete", "kind": "item", "id": NAME},
        ]}))
        self.assertTrue(removal.edit.report.playable_path)
        with self.assertRaises(ValueError):
            review_combined_proposal(removal, reopened)
        self.assertEqual(canonical_studio_project(story, reopened), saved)

        airlock = next(row for row in json.loads(story)["story"]["scenes"] if row["id"] == "Airlock")
        update = preview_ai_response(story, json.dumps({"operations": [{
            "op": "put", "kind": "scene", "entity": {**airlock, "title": "Rettungsschleuse"},
        }]}))
        review_combined_proposal(update, reopened)
        edited = accept_proposal(story, update)
        self.assertIn("Rettungsschleuse", edited)
        combined = canonical_studio_project(edited, reopened)
        reopened_story, after = parse_studio_project(combined)
        doc = parse_document(compose_story_project(reopened_story, after))
        step, = next(s.steps for s in doc.interaction_sequences
                     if (s.room, s.hotspot_id, s.verb) == (ROOM, "StatusPanel", "Open"))
        self.assertEqual((step.hotspot_id, step.x, step.y), (TARGET, 112, 80))
        source = next(r for r in doc.rooms if r.name == "Control")
        lamp = next(h for h in source.hotspots if h.id == NAME)
        self.assertEqual((lamp.x, lamp.y, len(lamp.sprite_pixels)), (208, 72, 256))


if __name__ == "__main__":
    unittest.main()
