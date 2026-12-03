"""Generate a native CHAR with the same explicit slot plan the Studio uses."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.localization import charset_plan, parse_catalog
from adventure_studio.studio_font_conversion import prepare_scalable_font, preview_scalable_font, accept_scalable_font_preview
from test_studio_native_charset_assignment import valid_charset


class StudioFontConversionTest(unittest.TestCase):
    def setUp(self):
        self.payload = valid_charset()
        self.catalog = json.dumps({"format_version": 1, "source_language": "de", "languages": ["de"],
                                   "lines": [{"id": "test.label", "translations": {"de": "ä"}}]})
        self.received = ()

    def builder(self, catalog, latin, cjk, tool, output):
        self.received = catalog, latin, cjk, tool
        plan = charset_plan(parse_catalog(catalog))
        files = {"multilingual-font.char": self.payload, "multilingual-font.bmp": b"BM test output"}
        for n, data in files.items():
            (output / n).write_bytes(data)
        glyphs = {f"{code:02X}": chr(code) for code in range(32, 127)}
        glyphs.update({f"{slot:02X}": char for char, slot in plan.extra_glyphs})
        return {"format_version": 1, "glyph_map": glyphs,
                "catalog_sha256": sha256(catalog.encode()).hexdigest(),
                "char_sha256": sha256(self.payload).hexdigest()}

    def sources(self, directory):
        font, tool = Path(directory) / "user.ttf", Path(directory) / "char"
        font.write_bytes(b"fixture path; real renderer tested separately")
        tool.write_bytes(b"fixture test compiler path")
        return font, tool

    def test_exact_native_preview_has_the_canonical_mapping_and_source_identity(self):
        with TemporaryDirectory() as work:
            source, executable = self.sources(work)
            prepared = prepare_scalable_font(source, executable, self.catalog, builder=self.builder)
            self.assertEqual(prepared.assignment.char_bytes, self.payload)
            self.assertEqual(prepared.assignment.special_mapping, (("ä", 128),))
            self.assertEqual(prepared.scumm_bitmap, b"BM test output")
            self.assertEqual(prepared.font_sha256, sha256(source.read_bytes()).hexdigest())
            self.assertEqual(self.received[1:], (source, source, executable))

    def test_missing_or_different_native_output_is_not_adoptable(self):
        with TemporaryDirectory() as work:
            font, tool = self.sources(work)
            def wrong(*a):
                manifest = self.builder(*a)
                return dict(manifest, char_sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "Prüfsumme"):
                prepare_scalable_font(font, tool, self.catalog, builder=wrong)

    def test_empty_catalog_uses_ascii_and_has_no_declared_extended_slots(self):
        with TemporaryDirectory() as work:
            source, executable = self.sources(work)
            prepared = prepare_scalable_font(source, executable, builder=self.builder)
            self.assertEqual(prepared.assignment.special_mapping, ())
            self.assertEqual(charset_plan(parse_catalog(self.received[0])).extra_glyphs, ())

    def test_only_the_reviewed_source_catalog_and_project_can_be_adopted(self):
        with TemporaryDirectory() as work:
            font, tool = self.sources(work)
            raw = '{"game":"Lighthouse"}'
            preview = preview_scalable_font(raw, font, tool, self.catalog, builder=self.builder)
            accepted = accept_scalable_font_preview(raw, font, self.catalog, preview)
            self.assertEqual(accepted, preview.prepared.assignment)
            for changed_raw, catalog in ((raw + "\n", self.catalog), (raw, None)):
                with self.subTest(catalog=catalog), self.assertRaisesRegex(ValueError, "nochmals prüfen"):
                    accept_scalable_font_preview(changed_raw, font, catalog, preview)
            font.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "nochmals prüfen"):
                accept_scalable_font_preview(raw, font, self.catalog, preview)
