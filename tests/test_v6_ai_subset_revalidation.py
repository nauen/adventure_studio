"""Independently reviewed AI changes are revalidated as a new proposal."""
import json
import unittest

from adventure_studio.story_ai import preview_ai_response, revise_ai_proposal
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_service import accept_proposal, change_scene
from test_v6_ai_review_and_play_contract import REQUEST, STORY, response


class AiSubsetRevalidationTests(unittest.TestCase):
    def setUp(self):
        self.raw = STORY.read_text()
        payload = {"request": REQUEST, "story": json.loads(self.raw)}
        data = json.loads(response("", json.dumps(payload)))
        scene = payload["story"]["story"]["scenes"][0]
        self.extra_description = "Nicht gewuenschter Nebel am Hafen."
        data["operations"].append({
            "op": "put", "kind": "scene",
            "entity": {**scene, "description": self.extra_description},
        })
        self.preview = preview_ai_response(self.raw, json.dumps(data))

    def test_keep_the_puzzle_and_position_while_rejecting_optional_scene_text(self):
        reduced = revise_ai_proposal(self.raw, self.preview, [0, 1, 2, 3])
        self.assertNotIn(self.extra_description, reduced.edit.story_json)
        accepted = parse_story_document(accept_proposal(self.raw, reduced))
        self.assertEqual(accepted.puzzles[0].requires, ("CopperKey",))
        self.assertEqual([(p.item_id, p.x, p.y) for p in accepted.placements], [("CopperKey", 205, 106)])
        self.assertIn(self.extra_description, self.preview.edit.story_json)
        self.assertIn("take:CopperKey", reduced.edit.report.playable_path)

    def test_missing_dependency_and_stale_or_invalid_choices_are_rejected(self):
        changed = change_scene(self.raw, "Harbor", "Neuer Titel", "Kein Nebel").story_json
        with self.assertRaises(ValueError):
            revise_ai_proposal(changed, self.preview, [0, 1, 2, 3])
        for indices in ([3], [], [-1], [True], [5], [0, 0]):
            with self.subTest(indices=indices), self.assertRaises(ValueError):
                revise_ai_proposal(self.raw, self.preview, indices)
        self.assertEqual(parse_story_document(self.raw).puzzles[0].requires, ("Key",))

    def test_asset_metadata_does_not_count_as_an_exportable_resource(self):
        payload = {"request": REQUEST, "story": json.loads(self.raw)}
        data = json.loads(response("", json.dumps(payload)))
        data["operations"].append({
            "op": "put", "kind": "asset", "entity": {
                "id": "CopperArtwork", "target_kind": "item", "target_id": "CopperKey",
                "asset_kind": "object_sprite", "source_id": "catalogue-v1", "digest": "a" * 64
            }
        })
        proposal = preview_ai_response(self.raw, json.dumps(data))
        self.assertIn("ASSET_REFERENCE_UNSUPPORTED", proposal.edit.report.export_warning)
        reduced = revise_ai_proposal(self.raw, proposal, [0, 1, 2, 3])
        self.assertNotIn("ASSET_REFERENCE_UNSUPPORTED", reduced.edit.report.export_warning)
        accepted = parse_story_document(accept_proposal(self.raw, reduced))
        self.assertEqual(accepted.assets, ())
        self.assertEqual(accepted.puzzles[0].requires, ("CopperKey",))
