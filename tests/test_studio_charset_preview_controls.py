import json
from pathlib import Path
import tempfile
import unittest

from test_scumm_native_charset import charset
from adventure_studio.studio_charset_preview_controls import review_charset_upload


class CharsetUploadPreviewTests(unittest.TestCase):
    def test_reads_native_upload_without_modifying_it(self):
        with tempfile.TemporaryDirectory() as path:
            source = Path(path) / "fixture.char"
            native = charset()
            source.write_bytes(native)
            info, image, covered = review_charset_upload(source, None, "")
            self.assertIn("1 von 2 Slots", info)
            self.assertIn("nicht übernommen", info)
            self.assertGreater(image.width, image.height)
            self.assertEqual(covered, [])
            self.assertEqual(source.read_bytes(), native)

    def test_rejects_malformed_mapping_without_guessing_a_glyph(self):
        with tempfile.TemporaryDirectory() as path:
            source = Path(path) / "fixture.char"
            source.write_bytes(charset())
            for value in (json.dumps({"ä": True}), '{"ä":128,"ä":129}', '{"AB":142}', '[]'):
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Zuordnung"):
                    review_charset_upload(source, None, value)
