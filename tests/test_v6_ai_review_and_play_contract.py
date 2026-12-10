"""Protected phase-4 preparation: actual declarative logic, not a mock game."""
import json
from pathlib import Path
import unittest

from adventure_studio.story_ai import propose_story_change
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.studio_service import accept_proposal, report_text


STORY = Path(__file__).resolve().parents[1] / "examples" / "mini_story.json"
REQUEST = "Die Kellertür soll einen neuen Kupferschlüssel brauchen. Lass den alten Schlüssel liegen."


def response(system, user):
    payload = json.loads(user)
    assert payload["request"] == REQUEST and payload["story"]["story"]["starting_scene_id"] == "Harbor"
    original = payload["story"]["story"]
    item = original["items"][0]
    puzzle = original["puzzles"][0]
    return json.dumps({"operations": [
        {"op": "put", "kind": "item", "entity": {**item, "keep_unreferenced": True}},
        {"op": "put", "kind": "item", "entity": {
            "id": "CopperKey", "name": "Kupferschluessel", "description": "Der neue Schluessel.",
            "scene_id": "Harbor", "role": "pickup"}},
        {"op": "put", "kind": "placement", "entity": {"item_id": "CopperKey", "x": 205, "y": 106}},
        {"op": "put", "kind": "puzzle", "entity": {**puzzle, "requires": ["CopperKey"]}},
    ]})


class AiReviewAndPlayContract(unittest.TestCase):
    def setUp(self):
        self.raw = STORY.read_text()
        self.proposal = propose_story_change(self.raw, REQUEST, response)

    def test_confirmed_puzzle_really_requires_the_new_pickup(self):
        self.assertEqual(parse_story_document(self.raw).puzzles[0].requires, ("Key",))
        self.assertIn("take:CopperKey", self.proposal.edit.report.playable_path)
        self.assertNotIn("take:Key", self.proposal.edit.report.playable_path)
        edited = parse_story_document(accept_proposal(self.raw, self.proposal))
        room = compile_story_to_scumm(edited).rooms[0]
        self.assertEqual({pickup.id for pickup in room.hotspots if pickup.pickup}, {"Key", "CopperKey"})
        self.assertEqual(edited.puzzles[0].requires, ("CopperKey",))
        self.assertEqual((edited.placements[0].x, edited.placements[0].y), (205, 106))
        with self.assertRaisesRegex(ValueError, "changed since preview"):
            accept_proposal(self.proposal.edit.story_json, self.proposal)

    def test_author_can_review_old_requirement_new_requirement_and_position_without_json(self):
        visible = report_text(self.proposal.edit.report)
        self.assertIn("Kupferschluessel", visible)
        requirement = next((line for line in visible.splitlines() if "Unlock" in line), "")
        self.assertRegex(requirement, r"\bKey\b.*\bCopperKey\b")
        placement = next((line for line in visible.splitlines() if "205" in line), "")
        self.assertIn("106", placement)
