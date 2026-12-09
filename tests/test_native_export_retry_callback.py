"""Keep a linked authored draft intact when export fails and is retried."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_selected_sequence_step, ROOM_POINT_DISTANCE_KIND
from examples.build_station import EXAMPLE, author_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class NativeExportRetryCallbackTest(unittest.TestCase):
    def test_exact_linked_project_is_resent_after_clearing_old_download(self):
        import gradio
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_selected_sequence_step(raw, "Service|StatusPanel|Push|var:Alarm|1",
                                            ROOM_POINT_DISTANCE_KIND, "var:SavedX", "var:SavedY", "var:Near", None,
                                            x=220, y=100)
        app = make_app()
        callback, = [f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == "native_game"]
        with patch("adventure_studio.studio_gradio.export_native_project",
                   side_effect=[RuntimeError("ScummC in Service:41: FixtureMissing"), Path("adventure.zip")]) as write:
            broken = callback(raw, "/test/scummc", True, story, None)
            self.assertIsNone(next(broken))
            write.assert_not_called()
            with self.assertRaisesRegex(gradio.Error, r"Service:41: FixtureMissing"):
                next(broken)
            retry = callback(raw, "/test/scummc", True, story, None)
            self.assertIsNone(next(retry))
            self.assertEqual(next(retry), "adventure.zip")
            with self.assertRaises(StopIteration):
                next(retry)
            self.assertEqual(write.call_count, 2)
            for record in write.call_args_list:
                self.assertEqual(record.args[:2], (raw, Path("/test/scummc")))
                self.assertEqual(record.kwargs, {"story_raw": story, "language_catalog_raw": None})
