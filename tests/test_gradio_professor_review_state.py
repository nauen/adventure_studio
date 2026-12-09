"""The revision picker must tolerate a late value from a discarded proposal."""
import asyncio
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.story_ai import preview_ai_response
from adventure_studio.studio_project import parse_studio_project
from test_professor_ai_review_path import EXAMPLE, MODEL_TEXT, NODE, author_project, operations


@unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
class ProfessorReviewStateTest(unittest.TestCase):
    def test_browser_can_submit_old_radio_after_rejecting_and_reopening(self):
        from gradio.state_holder import SessionState
        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            story, _ = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        pending = replace(preview_ai_response(story, operations()), validate_native_on_apply=True)
        app = make_app()
        fn = next(entry for entry in app.fns.values() if entry.fn.__name__ == "review_controls")
        session = SessionState(app)
        session[fn.inputs[0]._id] = pending

        async def restore():
            # The radio still has an empty server schema after rejection; a
            # slow browser can send the previous selection alongside new state.
            args = await app.preprocess_data(fn, [None, "PreviousDialogue"], session)
            return fn.fn(*args)

        result = asyncio.run(restore())
        self.assertTrue(result[0]["interactive"])
        self.assertTrue(result[2]["visible"])
        self.assertEqual(result[3]["value"], NODE)
        self.assertEqual(result[4], MODEL_TEXT)

    def test_transport_timeout_clears_previous_proposal_without_sending_native_assets(self):
        import json
        import os
        import sys
        from types import SimpleNamespace
        from unittest.mock import patch

        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn for entry in make_app().fns.values()}
        requests = []

        class ProviderError(Exception):
            pass

        class Unavailable(ProviderError):
            pass

        class StatusError(ProviderError):
            status_code = 429

        def create(**payload):
            requests.append(payload)
            if len(requests) == 1:
                return SimpleNamespace(output_text=operations())
            error = Unavailable if len(requests) == 2 else StatusError
            raise error("private provider endpoint and credentials must not reach the Studio form")

        fake_sdk = SimpleNamespace(OpenAI=lambda **_: SimpleNamespace(responses=SimpleNamespace(create=create)),
                                   OpenAIError=ProviderError, APIConnectionError=Unavailable,
                                   APIStatusError=StatusError)
        with patch.dict(sys.modules, {"openai": fake_sdk}), patch.dict(os.environ, {"OPENAI_API_KEY": "fixture"}):
            first, _ = callbacks["propose_ai"](story, "Zeige den Laborhinweis.", native, True)
            self.assertIsNotNone(first)
            blocked, report = callbacks["propose_ai"](story, "Ändere den Hinweis nochmals.", native, True)
            refused, http_report = callbacks["propose_ai"](story, "Noch ein Vorschlag.", native, True)
        self.assertIsNone(blocked)
        self.assertIsNone(refused)
        self.assertIn("HTTP 429", http_report)
        self.assertNotIn("private provider endpoint", http_report)
        self.assertIn("nicht erreichbar", report)
        self.assertNotIn("private provider endpoint", report)
        for payload in requests:
            self.assertFalse(payload["store"])
            sent = json.loads(payload["input"][-1]["content"])
            self.assertEqual(set(sent), {"story", "request"})
            self.assertNotIn("costumes", sent["story"])
            self.assertNotIn("sound_assets", sent["story"])
