import unittest

from adventure_studio.localization import LanguageCatalog, LocalizedLine
from adventure_studio.scumm_native_charset import NativeCharset, NativeGlyph
from adventure_studio.studio_native_charset_preview import preview_catalog_charset


class CatalogPreviewTests(unittest.TestCase):
    def catalog(self, text):
        return LanguageCatalog("de", ("de",), (LocalizedLine("room", (("de", text),)),))

    def charset(self, slots):
        return NativeCharset(2, 8, tuple(range(15)), tuple(slots.get(i) for i in range(256)))

    def test_requires_an_explicit_mapping_for_non_ascii_even_when_a_slot_exists(self):
        shape = NativeGlyph(1, 1, 0, 0, b"\x01")
        font = self.charset({ord("A"): shape, 128: shape, 228: shape})
        rows = preview_catalog_charset(self.catalog("Aä"), font)
        self.assertEqual([(r.character, r.required_slot, r.status) for r in rows],
                         [("A", 65, "vorhanden"), ("ä", 128, "Zuordnung fehlt")])
        exact = preview_catalog_charset(self.catalog("Aä"), font, {"ä": 128})
        self.assertEqual(exact[-1].status, "vorhanden")
        wrong = preview_catalog_charset(self.catalog("Aä"), font, {"ä": 228})
        self.assertEqual(wrong[-1].status, "Slot stimmt nicht")

    def test_space_may_be_blank_but_an_unrenderable_character_is_not(self):
        blank = NativeGlyph(1, 1, 0, 0, b"\x00")
        font = self.charset({32: blank, 65: blank})
        rows = preview_catalog_charset(self.catalog(" A?"), font)
        self.assertEqual([(r.character,r.status) for r in rows],
                         [(" ", "vorhanden"), ("?", "Glyph fehlt"), ("A", "Glyph leer")])
