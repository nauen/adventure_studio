from pathlib import Path
from unittest import TestCase

from adventure_studio.localization import canonical_catalog_json, parse_catalog
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_language_catalog import (
    catalog_editor_rows, current_source_texts, new_language_catalog,
    put_catalog_entry, remove_obsolete_catalog_entry, translation_page, stage_translation_page,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project_with_catalog
from adventure_studio.story_localization import validate_story_catalog
from adventure_studio.studio_sequences import compose_story_project

STORY = Path(__file__).parents[1] / "examples" / "mini_story.json"


class StudioLanguageCatalogEditorTest(TestCase):
    def test_create_an_incomplete_catalog_save_reopen_and_fill_a_single_row(self):
        story = STORY.read_text()
        raw = compose_story_project(story)
        source = current_source_texts(parse_document(raw), story)
        catalog = new_language_catalog("de", ("en", "fr"))
        self.assertTrue(all(row.status == "missing" for row in catalog_editor_rows(catalog, source)))
        key = "room.harbor.object.key.description"
        changed = put_catalog_entry(catalog, source, key, source[key], {"en": "A rusty key.", "fr": "Une clé rouillée."})
        data = canonical_studio_project(story, raw, canonical_catalog_json(changed))
        _, opened, i18n = parse_studio_project_with_catalog(data)
        rows = {row.key: row for row in catalog_editor_rows(parse_catalog(i18n),
                                                          current_source_texts(parse_document(opened), story))}
        self.assertEqual(rows[key].status, "translated")
        self.assertEqual(dict(rows[key].translations)["fr"], "Une clé rouillée.")
        self.assertEqual(sum(r.status == "translated" for r in rows.values()), 1)
        self.assertEqual(data, canonical_studio_project(story, opened, i18n))
        with self.assertRaisesRegex(ValueError, "missing="):
            validate_story_catalog(parse_document(opened), parse_catalog(i18n))

    def test_update_is_lossless_and_stale_or_removed_sources_need_explicit_action(self):
        current = {"room.one.description": "Früh am Morgen", "room.two.goal": "Done"}
        first, second = current
        catalog = new_language_catalog("de", ("en",))
        catalog = put_catalog_entry(catalog, current, first, current[first], {"en": "Early morning"})
        catalog = put_catalog_entry(catalog, current, second, current[second], {"en": "Finished"})
        new_source = {first: "Spät am Abend", "room.three.description": "Flur"}
        self.assertEqual({row.key: row.status for row in catalog_editor_rows(catalog, new_source)},
                         {first: "review", second: "removed", "room.three.description": "missing"})
        with self.assertRaisesRegex(ValueError, "geändert"):
            put_catalog_entry(catalog, new_source, first, current[first], {"en": "Late at night"})
        with self.assertRaisesRegex(ValueError, "Nur bestätigte"):
            remove_obsolete_catalog_entry(catalog, new_source, first, current[first])
        updated = put_catalog_entry(catalog, new_source, first, new_source[first], {"en": "Late at night"})
        self.assertEqual(len(updated.lines), 2)
        cleaned = remove_obsolete_catalog_entry(updated, new_source, second, current[second])
        self.assertEqual(len(cleaned.lines), 1)
        self.assertEqual(dict(cleaned.lines[0].translations), {"de": "Spät am Abend", "en": "Late at night"})

    def test_accepts_more_than_sixteen_languages_and_preserves_catalog_validation(self):
        targets = ("ar", "cs", "da", "en", "es", "fi", "fr", "it", "ja", "ko", "nl", "no", "pl", "pt", "sv", "tr")
        catalog = new_language_catalog("de", targets)
        opened = parse_catalog(canonical_catalog_json(catalog))
        self.assertEqual(opened.languages, tuple(sorted(("de", *targets))))
        self.assertEqual(dict(catalog_editor_rows(opened, {"valid.key": "Text"})[0].translations)["tr"], "")
        with self.assertRaises(ValueError):
            new_language_catalog("de", ("de",))
        with self.assertRaises(ValueError):
            put_catalog_entry(catalog, {"valid.key": "Text"}, "valid.key", "Text", {"en": "only one"})


    def test_language_pages_keep_other_languages_and_uncommitted_page_edits(self):
        targets = ("ar", "cs", "da", "en", "es", "fi", "fr", "it", "ja", "ko", "nl", "no", "pl", "pt", "sv", "tr")
        current = {"room.harbor.label": "Hafen"}
        catalog = new_language_catalog("de", targets)
        first = {lang: f"Text {lang}" for lang in targets}
        catalog = put_catalog_entry(catalog, current, "room.harbor.label", "Hafen", first)
        row, = catalog_editor_rows(catalog, current)
        self.assertEqual(len(translation_page(row, 0)), 15)
        self.assertEqual(translation_page(row, 1), (("tr", "Text tr"),))
        draft = stage_translation_page(row, 0, {}, ("New Arabic", *(v for _, v in translation_page(row, 0)[1:])))
        draft = stage_translation_page(row, 1, draft, ("New Turkish",))
        self.assertEqual(translation_page(row, 0, draft)[0], ("ar", "New Arabic"))
        self.assertEqual(translation_page(row, 1, draft), (("tr", "New Turkish"),))
        saved = put_catalog_entry(catalog, current, row.key, row.source, dict(draft))
        opened = parse_catalog(canonical_catalog_json(saved))
        self.assertEqual(dict(opened.lines[0].translations), {**first, "de": "Hafen", "ar": "New Arabic", "tr": "New Turkish"})
        with self.assertRaises(ValueError):
            translation_page(row, 2)
