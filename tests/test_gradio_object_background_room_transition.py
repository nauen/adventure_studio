"""Background previews tolerate a room change with the previous object still selected."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class BackgroundRoomTransitionTest(unittest.TestCase):
    def test_preview_clears_the_old_room_object_but_edit_stays_validated(self):
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        app = make_app()
        preview, = [e for e in app.fns.values()
                    if getattr(e.fn, "__qualname__", "") ==
                    "build_object_background_key_controls.<locals>.get_selected"]
        apply, = [e for e in app.fns.values()
                  if getattr(e.fn, "__qualname__", "") ==
                  "build_object_background_key_controls.<locals>.apply"]
        self.assertFalse(preview.preprocess)
        self.assertTrue(apply.preprocess)

        stale = preview.fn(raw, "Service", "Tool", 1)
        self.assertIsNone(stale[0])
        self.assertFalse(stale[-1]["interactive"])
        current = preview.fn(raw, "Service", "StatusPanel", 1)
        self.assertEqual(current[0], ("Service", "StatusPanel"))
        self.assertTrue(current[-1]["interactive"])
