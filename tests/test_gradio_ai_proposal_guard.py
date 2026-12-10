"""Verify the actual Story preview controls with an offline provider fixture."""
import importlib.util
import unittest
from unittest.mock import patch

from adventure_studio.story_document import parse_story_document
from test_v6_ai_review_and_play_contract import STORY, REQUEST, response


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class StoryPreviewGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from adventure_studio.studio_gradio import make_app
        cls.callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}

    def test_explicit_discard_and_safe_rejection_touch_only_pending_and_notice(self):
        import gradio as gr
        original = STORY.read_text()
        propose, discard, confirm = (self.callbacks[x] for x in ("propose_ai", "discard_proposal", "confirm"))
        self.assertEqual(discard.outputs, propose.outputs)
        with patch("adventure_studio.ai_provider.generate_openai_operations", side_effect=response):
            proposal, description = propose.fn(original, REQUEST)
        self.assertIsNotNone(proposal)
        self.assertIn("Benötigt: Key → CopperKey", description)

        blank, status = discard.fn()
        self.assertIsNone(blank)
        self.assertIn("nicht geändert", status)
        with self.assertRaisesRegex(gr.Error, "zuerst eine Änderung"):
            confirm.fn(original, blank)

        with patch("adventure_studio.ai_provider.generate_openai_operations", return_value='{"operations": []}'):
            blank, status = propose.fn(original, REQUEST)
        self.assertIsNone(blank)
        self.assertIn("Kein gültiger Vorschlag", status)
        self.assertEqual(parse_story_document(original).puzzles[0].requires, ("Key",))

        with patch("adventure_studio.ai_provider.generate_openai_operations", side_effect=response):
            reviewed, _ = propose.fn(original, REQUEST)
        from adventure_studio.studio_ai_review import AISelectionReview
        review = AISelectionReview.from_proposal(reviewed)
        changed, blank, *_ = confirm.fn(original, reviewed, review, list(review.selected))
        self.assertIsNone(blank)
        self.assertEqual(parse_story_document(changed).puzzles[0].requires, ("CopperKey",))

    def test_invalid_import_clears_the_previous_slot_instead_of_leaving_it_armed(self):
        original = STORY.read_text()
        imported = self.callbacks["propose_imported"]
        self.assertEqual(imported.outputs, self.callbacks["discard_proposal"].outputs)
        pending, status = imported.fn(original, "not json")
        self.assertIsNone(pending)
        self.assertIn("nicht geändert", status)
