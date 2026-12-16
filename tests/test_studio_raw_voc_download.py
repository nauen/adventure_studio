"""Standalone raw2voc exchange must preserve the exact PCM and optional filename."""
from importlib.util import find_spec
from pathlib import Path
from shutil import rmtree
from unittest import TestCase, skipUnless

from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.studio_raw_pcm_sound import export_raw_voc

RAW = bytes(range(256))


class RawVocDownloadTest(TestCase):
    def assert_file(self, path, name, rate):
        p = Path(path)
        try:
            self.assertEqual(p.name, name)
            self.assertEqual(p.read_bytes(), encode_raw_pcm(RAW, rate).data)
        finally:
            rmtree(p.parent)

    def test_exact_default_and_named_file(self):
        path, report = export_raw_voc(RAW, 22050)
        self.assert_file(path, "output.voc", 22050)
        self.assertEqual(report.requested_hz, 22050)
        path, report = export_raw_voc(RAW, 8000, "Ansage ö.VOC")
        self.assert_file(path, "Ansage ö.VOC", 8000)
        self.assertEqual(report.native_hz, 8000)

    def test_rejects_directory_like_names_and_unrepresentable_rate(self):
        for name in ("/tmp/file", "../file", "dir\\file", ".", "..", "zero\0file"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                export_raw_voc(RAW, 22050, name)
        with self.assertRaises(ValueError):
            export_raw_voc(RAW, 1000)
        with self.assertRaises(ValueError):
            export_raw_voc(b"", 22050)

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_callback_needs_no_loaded_project_and_keeps_import_separate(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        [callback] = [f for f in app.fns.values()
                      if any(getattr(w, "elem_id", None) == "native-raw-pcm-download-status" for w in f.outputs)
                      and len(f.inputs) == 3]
        self.assertEqual([w.elem_id for w in callback.inputs],
                         ["native-raw-pcm-file", "native-raw-pcm-rate", "native-raw-pcm-filename"])
        path, report = callback.fn(RAW, 8000, "Testton")
        self.assert_file(path, "Testton.voc", 8000)
        self.assertIn("Kein Projekt geändert", report)
        path, report = callback.fn(RAW, 7, None)
        self.assertIsNone(path)
        self.assertIn("darstellen", report)
