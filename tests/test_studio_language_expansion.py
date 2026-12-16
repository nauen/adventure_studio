from unittest import TestCase

from adventure_studio.localization import canonical_catalog_json
from adventure_studio.studio_language_catalog import new_language_catalog, put_catalog_entry
from adventure_studio.studio_language_expansion import (
    begin_language_expansion, decode_language_expansion, encode_language_expansion,
    expansion_readiness, finish_language_expansion, update_expansion_line,
)


class LanguageExpansionTest(TestCase):
    def setUp(self):
        self.current = {"room.one.text": "Grünes Licht", "room.two.text": "Offene Tür"}
        self.catalog = new_language_catalog("de", ("en", "fr"))
        for key, source in self.current.items():
            self.catalog = put_catalog_entry(self.catalog, self.current, key, source,
                                             {"en": f"Saved {key}", "fr": f"Gardé {key}"})

    def test_partial_roundtrip_preserves_complete_base_and_blocks_activation(self):
        before = canonical_catalog_json(self.catalog)
        draft = begin_language_expansion(self.catalog, self.current, "tr")
        key = "room.two.text"
        part = update_expansion_line(self.catalog, self.current, draft, key, self.current[key], "Açık kapı")
        self.assertEqual(part, decode_language_expansion(self.catalog, encode_language_expansion(self.catalog, part)))
        self.assertEqual(expansion_readiness(self.current, part),
                         {"room.one.text": "missing", "room.two.text": "translated"})
        with self.assertRaisesRegex(ValueError, "fehlenden"):
            finish_language_expansion(self.catalog, self.current, part)
        self.assertEqual(canonical_catalog_json(self.catalog), before)

    def test_activation_adds_exactly_one_language_without_rewriting_old_text(self):
        draft = begin_language_expansion(self.catalog, self.current, "tr")
        translated = {"room.one.text": "Yeşil ışık", "room.two.text": "Açık kapı"}
        for key, text in translated.items():
            draft = update_expansion_line(self.catalog, self.current, draft, key, self.current[key], text)
        finished = finish_language_expansion(self.catalog, self.current, draft)
        self.assertEqual(finished.languages, ("de", "en", "fr", "tr"))
        old = {row.id: dict(row.translations) for row in self.catalog.lines}
        self.assertEqual({row.id: dict(row.translations) for row in finished.lines},
                         {key: {**texts, "tr": translated[key]} for key, texts in old.items()})

    def test_stale_source_never_becomes_a_verified_translation(self):
        draft = begin_language_expansion(self.catalog, self.current, "tr")
        key = "room.one.text"
        draft = update_expansion_line(self.catalog, self.current, draft, key, self.current[key], "Yeşil ışık")
        updated = {**self.current, key: "Rotes Licht"}
        self.assertEqual(expansion_readiness(updated, draft)[key], "review")
        with self.assertRaisesRegex(ValueError, "geändert"):
            update_expansion_line(self.catalog, updated, draft, key, self.current[key], "Eski")

    def test_rejects_duplicate_target_malformed_draft_and_incomplete_base(self):
        with self.assertRaisesRegex(ValueError, "neue Zielsprache"):
            begin_language_expansion(self.catalog, self.current, "de")
        with self.assertRaisesRegex(ValueError, "vorhandenen Katalog"):
            begin_language_expansion(new_language_catalog("de", ("en",)), self.current, "tr")
        with self.assertRaisesRegex(ValueError, "Ungültiger Entwurf"):
            decode_language_expansion(self.catalog, {"language": "tr", "lines": [{}]})
        row = {"id": "room.one.text", "source": "Grünes Licht", "text": "Yeşil ışık"}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            decode_language_expansion(self.catalog, {"language": "tr", "lines": [row, row]})
