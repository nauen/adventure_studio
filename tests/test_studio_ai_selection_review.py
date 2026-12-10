import json
import unittest

from adventure_studio.studio_ai_review import AISelectionReview
from adventure_studio.story_ai import preview_ai_response
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_service import change_scene
from test_v6_ai_review_and_play_contract import REQUEST, STORY, response


class AISelectionReviewTests(unittest.TestCase):
    def setUp(self):
        self.raw = STORY.read_text()
        payload = {"request": REQUEST, "story": json.loads(self.raw)}
        data = json.loads(response("", json.dumps(payload)))
        scene = payload["story"]["story"]["scenes"][0]
        self.fog = "Dichter Nebel verdeckt den Hafen."
        data["operations"].append({"op": "put", "kind": "scene",
                                   "entity": {**scene, "description": self.fog}})
        self.review = AISelectionReview.from_proposal(preview_ai_response(self.raw, json.dumps(data)))

    def test_selected_changes_have_visible_names_and_require_recheck_before_apply(self):
        labels = dict((identifier, label) for label, identifier in self.review.choices())
        self.assertIn("Position: Kupferschluessel", labels[2])
        self.assertIn("Szene:", labels[4])
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            self.review.accept(self.raw, [0, 1, 2, 3])
        narrowed = self.review.recheck(self.raw, [3, 0, 2, 1])
        self.assertEqual(self.review.choices(), narrowed.choices())
        accepted = narrowed.accept(self.raw, [0, 1, 2, 3])
        self.assertNotIn(self.fog, accepted)
        self.assertEqual(parse_story_document(accepted).puzzles[0].requires, ("CopperKey",))
        self.assertIn(self.fog, self.review.accept(self.raw, list(labels)))

    def test_failed_or_stale_recheck_cannot_arm_a_different_selection(self):
        with self.assertRaises(ValueError):
            self.review.recheck(self.raw, [3])
        for indices in ([3], [False, 1, 2, 3, 4], [0, 1, 2, 3, 3]):
            with self.subTest(indices=indices), self.assertRaisesRegex(ValueError, "erneut prüfen"):
                self.review.accept(self.raw, indices)
        other = change_scene(self.raw, "Harbor", "Neuer Titel", "Kein Nebel").story_json
        with self.assertRaises(ValueError):
            self.review.accept(other, [0, 1, 2, 3, 4])
        self.assertEqual(parse_story_document(self.raw).puzzles[0].requires, ("Key",))
