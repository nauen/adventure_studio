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
        from adventure_studio.music_demo import original_midi_theme
        from adventure_studio.studio_sequences import import_room_music
        from adventure_studio.scumm_project import export_document, parse_document
        midi_bytes = original_midi_theme()
        with tempfile.TemporaryDirectory() as work:
            midi = Path(work) / "layer.mid"
            midi.write_bytes(midi_bytes)
            raw = import_room_music(raw, "Service", "RetryLayer", midi, assign=False)
        raw = append_selected_sequence_step(raw, "Service|StatusPanel|Push|var:Alarm|1",
                                            "Musik starten", None, None, "RetryLayer", None)
        exports = []

        def observe_export(draft, _scummc, _path, **__):
            with tempfile.TemporaryDirectory() as work:
                export_document(parse_document(draft), Path(work))
                exports.append((Path(work) / "RetryLayer.mid").read_bytes())
            if len(exports) == 1:
                raise RuntimeError("ScummC in Service:41: FixtureMissing")
            return Path("adventure.zip")

        app = make_app()
        callback, = [f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == "native_game"]
        with patch("adventure_studio.studio_gradio.export_native_project",
                   side_effect=observe_export) as write:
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
            self.assertEqual(exports, [midi_bytes, midi_bytes])
            for record in write.call_args_list:
                self.assertEqual(record.args[:2], (raw, Path("/test/scummc")))
                self.assertEqual(record.kwargs, {"story_raw": story, "language_catalog_raw": None})
