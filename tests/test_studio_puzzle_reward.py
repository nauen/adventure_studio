"""One authoring path: a local puzzle yields a portable item for the next goal."""
import unittest
from dataclasses import replace
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_service import add_local_puzzle, add_puzzle_reward
from adventure_studio.story import compile_story, verify_story
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document, canonical_json
from adventure_studio.scumm_assets import initially_hidden_objects, scummc_room_source
from adventure_studio.studio_sequences import compose_story_project


class PuzzleRewardTest(unittest.TestCase):
    def test_story_solver_and_export_agree_on_portable_reward(self):
        story, native = parse_studio_project(new_adventure(
            "Nachtwache", "Logbuch retten", "Kai", "Fenna wartet",
            "Kajute", "Hier liegt das Logbuch", "Schluessel",
            "Er oeffnet das Boot", "Die Kajute ist offen."))
        local = add_local_puzzle(story, "GoalKajute", "Logbuch", "Vaters Truhe",
                                 "Vaters Truhe.", "Die Truhe ist offen.",
                                 "ItemSchluessel", True).story_json
        previous = compose_story_project(local, native)
        painted = parse_document(previous)
        painted = replace(painted, rooms=tuple(replace(r,authored_background=True) for r in painted.rooms))
        previous = canonical_json(painted)
        with_reward = add_puzzle_reward(local, "Logbuch", "ItemLogbuch",
                                        "Vaters Logbuch", "Die letzte sichere Route.").story_json
        completed = add_local_puzzle(with_reward, "StartKai", "Hafenkarte", "Hafenkarte",
                                     "Hier kann ich die Route vergleichen.",
                                     "Der sichere Kurs steht fest.", "ItemLogbuch", True).story_json
        model = parse_story_document(completed)
        item = next(i for i in model.items if i.id == "ItemLogbuch")
        self.assertEqual(item.given_by_puzzle, "Logbuch")
        self.assertNotIn("take:ItemLogbuch", [a.id for a in compile_story(model).actions])
        path = verify_story(model)
        self.assertLess(path.index("solve:Logbuch"), path.index("solve:Hafenkarte"))
        combined = compose_story_project(completed, previous)
        saved_story, saved_native = parse_studio_project(canonical_studio_project(completed, combined))
        self.assertEqual(parse_story_document(saved_story), model)
        exported = parse_document(saved_native)
        # Relocating the final goal is a Story change, not a room resize.
        self.assertEqual([(r.geometry,r.pixels,r.walkboxes) for r in exported.rooms],
                         [(r.geometry,r.pixels,r.walkboxes) for r in painted.rooms])
        self.assertEqual([r.geometry.room_width for r in exported.rooms],[640,320])
        cabin = next(r for r in exported.rooms if r.name == "GoalKajute")
        book = next(h for h in cabin.hotspots if h.id=="ItemLogbuch")
        self.assertLessEqual(book.x+book.width,320)
        self.assertIn("ItemLogbuch", initially_hidden_objects(cabin))
        # SCUMM v6 uses class 32 for room hit testing independently of
        # object state. Even a reward over the chest must not intercept it.
        self.assertIn("setObjectClass(ItemLogbuch,[160]);",scummc_room_source(cabin))
        chest = next(r for r in cabin.use_rules if r.target_id == "DoorLocalLogbuch")
        self.assertEqual(chest.reward_items, ("ItemLogbuch",))
        harbor = next(r for r in exported.rooms if r.name == "StartKai")
        self.assertEqual(next(r.item_id for r in harbor.use_rules if r.target_id=="DoorLocalHafenkarte"),
                         "GoalKajute::ItemLogbuch")
        endings = [s for s in exported.interaction_sequences if s.story_generated
                   and any(type(step).__name__=="EndGameStep" for step in s.steps)]
        self.assertEqual([(s.room,s.hotspot_id,s.verb) for s in endings],
                         [("StartKai","DoorLocalHafenkarte","Use")])


if __name__ == "__main__":
    unittest.main()
