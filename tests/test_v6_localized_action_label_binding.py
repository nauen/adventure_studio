"""Preserve an action's optional translation key without changing its identity."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from examples.build_station import EXAMPLE, author_project


class LocalizedActionLabelBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_existing_unbound_document_does_not_gain_a_translation_key(self):
        raw, _ = save_custom_verb(self.raw, None, "Scan", 60, 192, ord("z"))
        self.assertNotIn("catalog_key", json.loads(raw)["custom_verbs"][0])

    def test_language_key_roundtrip_retention_and_explicit_clear(self):
        raw, identifier = save_custom_verb(self.raw, None, "Scan", 60, 192, ord("z"),
                                          catalog_key="action.ascustomverb0.label")
        raw = append_sequence_step(raw, "Service", "StatusPanel", identifier,
                                   "Raummeldung anzeigen", None, None, None, None,
                                   120, 45, subtitle="SCANNING")
        raw, same = save_custom_verb(raw, identifier, "Scan", 65, 192, ord("z"), centered=True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        self.assertEqual(same, identifier)
        self.assertEqual((doc.custom_verbs[0].catalog_key, doc.custom_verbs[0].key), ("action.ascustomverb0.label", ord("z")))
        self.assertEqual(json.loads(reopened)["custom_verbs"][0]["catalog_key"], "action.ascustomverb0.label")
        self.assertTrue(any(s.verb == identifier for s in doc.interaction_sequences))
        cleared, _ = save_custom_verb(reopened, identifier, "Scan", 65, 192, ord("z"), catalog_key=None)
        self.assertNotIn("catalog_key", json.loads(cleared)["custom_verbs"][0])
        self.assertIsNone(parse_document(cleared).custom_verbs[0].catalog_key)

    def test_invalid_key_cannot_be_stored(self):
        for bad in ("", "Bad key", "action.ascustomverb9.label", 42):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Textschlüssel"):
                save_custom_verb(self.raw, None, "Scan", 60, 192, catalog_key=bad)

    def test_only_the_action_owned_line_is_added_to_the_existing_catalog(self):
        from adventure_studio.localization import LanguageCatalog, LocalizedLine
        from adventure_studio.story_localization import (
            put_action_label, story_text_inventory, validate_story_catalog,
        )

        items = story_text_inventory(parse_document(self.raw))
        catalog = LanguageCatalog("en", ("de", "en"), tuple(
            LocalizedLine(key, (("de", text), ("en", text))) for key, text in items.items()))
        validate_story_catalog(parse_document(self.raw), catalog)

        key = "action.ascustomverb0.label"
        bound, _ = save_custom_verb(self.raw, None, "Scan", 60, 192, catalog_key=key)
        document = parse_document(bound)
        with self.assertRaisesRegex(ValueError, "missing=.*action"):
            validate_story_catalog(document, catalog)
        [verb] = document.custom_verbs
        result = put_action_label(catalog, verb, {"de": "Scannen"})
        self.assertEqual(len(result.lines), len(catalog.lines) + 1)
        lookup = {line.id: line for line in result.lines}
        self.assertEqual(dict(lookup[key].translations), {"de": "Scannen", "en": "Scan"})
        self.assertTrue(all(lookup[line.id] == line for line in catalog.lines))
        validate_story_catalog(document, result)
        result = put_action_label(result, verb, {"de": "Untersuchen"})
        self.assertEqual(len(result.lines), len(catalog.lines) + 1)
        with self.assertRaisesRegex(ValueError, "Übersetzung"):
            put_action_label(result, verb, {"fr": "Examiner"})
        detached, _ = save_custom_verb(bound, verb.id, "Scan", 60, 192, catalog_key=None)
        result = put_action_label(result, parse_document(detached).custom_verbs[0], {})
        self.assertEqual(result, catalog)

    def test_two_custom_actions_cannot_borrow_the_same_story_key(self):
        raw, _ = save_custom_verb(self.raw, None, "Scan", 60, 192,
                                  catalog_key="action.ascustomverb0.label")
        with self.assertRaisesRegex(ValueError, "Textschlüssel"):
            save_custom_verb(raw, None, "Test", 80, 192, catalog_key="action.ascustomverb0.label")

    def test_normal_editor_saves_and_reopens_a_catalogue_with_action_labels(self):
        try:
            import gradio
        except ImportError:
            self.skipTest("Studio dependencies not installed")
        from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json, parse_catalog
        from adventure_studio.story_localization import story_text_inventory, validate_story_catalog
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.studio_project import parse_studio_project_with_catalog

        initial = story_text_inventory(parse_document(self.raw))
        catalogue = LanguageCatalog("en", ("de", "en"), tuple(
            LocalizedLine(key, (("de", text), ("en", text))) for key, text in initial.items()))
        app = make_app()

        def handler(element, event):
            return next(fn for fn in app.fns.values()
                        if any(getattr(app.blocks.get(widget), "elem_id", None) == element
                               and trigger == event for widget, trigger in fn.targets))

        with TemporaryDirectory() as work:
            path = Path(work) / "translation.json"
            path.write_text(canonical_catalog_json(catalogue))
            form = handler("studio-custom-verb-multilingual", "input")
            checkbox, table = form.fn(self.raw, "", str(path), True)
            self.assertTrue(checkbox["visible"] and table["visible"])
            self.assertEqual(table["value"], [["de", ""]])

            save = handler("studio-custom-verb-save", "click")
            with self.assertRaises(gradio.Error):
                save.fn(self.raw, "", "", "Scan", 60, 192, "z", "left", "Open", str(path), True, [])
            values = save.fn(self.raw, "", "", "Scan", 60, 192, "z", "left", "Open", str(path), True,
                             [["de", "Scannen"]])
            fields = {widget.elem_id: data for widget, data in zip(save.outputs, values, strict=True)}
            project, new_catalog = values[0], fields["native-localization-catalog"]
            joined = canonical_studio_project(self.story, project, Path(new_catalog).read_text())
            _, reopened, translations = parse_studio_project_with_catalog(joined)
            doc = parse_document(reopened)
            validate_story_catalog(doc, parse_catalog(translations))
            _, table = form.fn(reopened, doc.custom_verbs[0].id, new_catalog)
            self.assertEqual(table["value"], [["de", "Scannen"]])
