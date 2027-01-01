"""One real authoring transition: preserve an authored entrance when adding a local ending."""
import unittest
import json
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_service import add_local_puzzle, report_text
from adventure_studio.story_protocol import parse_operations
from adventure_studio.story_changes import edit_story
from adventure_studio.story_document import parse_story_document, canonical_story_json
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import compose_story_project, author_exit_position


class NewLocalPuzzleTest(unittest.TestCase):
    def test_existing_passage_becomes_nonfinal_without_losing_native_position(self):
        story, native = parse_studio_project(new_adventure(
            "Nachtwache", "Logbuch retten", "Kai", "Fenna wartet",
            "Kajute", "Hier liegt das Logbuch", "Schluessel",
            "Er oeffnet das Boot", "Die Kajute ist offen."))
        original = parse_story_document(story)
        self.assertEqual(original.final_puzzle_id, "FirstGoal")
        native = author_exit_position(native, "StartKai", "Door", 56, 96,
                                      arrival_position=(94, 125))
        old = parse_document(native)
        edit = add_local_puzzle(story, "GoalKajute", "Logbuch", "Vaters Truhe", "Vaters verschlossene Truhe.", "Das Logbuch ist gerettet.",
                                "ItemSchluessel", True)
        updated = parse_story_document(edit.story_json)
        self.assertEqual(updated.final_puzzle_id, "Logbuch")
        self.assertEqual(updated.puzzles[0].legacy_route_index, 1)
        self.assertEqual(edit.report.final_goal_change, ("FirstGoal", "Logbuch"))
        self.assertIn("Spielziel geändert: FirstGoal → Logbuch", report_text(edit.report))
        merged = compose_story_project(edit.story_json, native)
        restored_story, restored_native = parse_studio_project(canonical_studio_project(edit.story_json, merged))
        self.assertEqual(parse_story_document(restored_story), updated)
        restored = parse_document(restored_native)
        before = next(h for h in old.rooms[0].hotspots if h.id == "Door")
        after = next(h for h in restored.rooms[0].hotspots if h.id == "Door")
        self.assertEqual((after.x, after.y, after.arrival_position, after.exit_destination),
                         (before.x, before.y, before.arrival_position, before.exit_destination))
        target = next(h for h in restored.rooms[1].hotspots if h.id == "DoorLocalLogbuch")
        self.assertEqual((target.label, target.description), ("Vaters Truhe", "Vaters verschlossene Truhe."))
        ends = [s for s in restored.interaction_sequences if s.story_generated
                and any(type(step).__name__ == "EndGameStep" for step in s.steps)]
        self.assertEqual([(s.room, s.hotspot_id, s.verb) for s in ends],
                         [("GoalKajute", "DoorLocalLogbuch", "Use")])
        self.assertEqual(canonical_story_json(updated), edit.story_json)
        # The pre-existing AI operation schema may omit the optional native
        # alias; editing the narrative must not rename the established route.
        request = {"operations": [{"op":"put","kind":"puzzle","entity":{
            "id":"FirstGoal","title":"Boot zugänglich","scene_id":"StartKai",
            "requires":["ItemSchluessel"],"opens_scene_id":"GoalKajute"}}]}
        revised, _ = edit_story(updated,parse_operations(json.dumps(request)))
        self.assertEqual(revised.puzzles[0].legacy_route_index,1)
        self.assertEqual(revised.final_puzzle_id,"Logbuch")


if __name__ == "__main__":
    unittest.main()
