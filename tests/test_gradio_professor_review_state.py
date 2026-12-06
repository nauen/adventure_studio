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
