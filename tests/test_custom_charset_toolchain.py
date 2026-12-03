"""Verify the custom font assigned to the compiler, not a native gameplay proof."""

import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from adventure_studio.localization import LanguageCatalog, LocalizedLine
from adventure_studio.scumm_toolchain import _stage_assigned_charset
from adventure_studio.studio_native_charset_assignment import NativeCharsetAssignment
from test_studio_native_charset_assignment import valid_charset


class CustomCharsetToolchainTest(unittest.TestCase):
    def test_exact_native_file_wins_only_after_combined_catalog_check(self):
        assignment = NativeCharsetAssignment(valid_charset(), (("ä", 128),))
        catalog = LanguageCatalog("de", ("de",), (LocalizedLine("voice_0000", (("de", "Tür ä"),)),))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            road = root / "road"
            road.mkdir()
            fonts = root / "multilingual-font.char"
            existing = b"existing font is not overwritten when validation fails"
            fonts.write_bytes(existing)
            with self.assertRaisesRegex(ValueError, "U\\+"):
                _stage_assigned_charset(assignment, root, road, catalog)
            self.assertEqual(fonts.read_bytes(), existing)
            self.assertFalse((road / fonts.name).exists())
            manifest = root / "language-package.json"
            manifest.write_text(json.dumps({"format_version": 1, "char_sha256": "old",
                                            "provenance": "existing"}), encoding="utf-8")
            repaired = LanguageCatalog("de", ("de",), (LocalizedLine("voice_0000", (("de", "Da ä."),)),))
            _stage_assigned_charset(assignment, root, road, repaired)
            self.assertEqual(fonts.read_bytes(), assignment.char_bytes)
            self.assertEqual((road / fonts.name).read_bytes(), assignment.char_bytes)
            current = json.loads(manifest.read_text())
            self.assertEqual(current, {"format_version": 1, "provenance": "existing",
                                       "char_sha256": sha256(assignment.char_bytes).hexdigest()})
