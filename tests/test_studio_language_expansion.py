import json
from pathlib import Path
from unittest import TestCase

from adventure_studio.localization import canonical_catalog_json
from adventure_studio.studio_language_catalog import new_language_catalog, put_catalog_entry
from adventure_studio.studio_language_expansion import (
    begin_language_expansion, decode_language_expansion, encode_language_expansion,
    expansion_readiness, finish_language_expansion, language_expansion_origin, require_no_language_expansion, update_expansion_line,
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

    def test_project_keeps_pending_work_outside_the_engine_catalog(self):
        from adventure_studio.studio_project import (
            canonical_studio_project, parse_studio_project_with_catalog,
            parse_studio_project_with_language_expansion,
        )
        story = (Path(__file__).parents[1] / "examples" / "mini_story.json").read_text()
        current = self.current
        draft = begin_language_expansion(self.catalog, current, "tr")
        key = "room.two.text"
        part = update_expansion_line(self.catalog, current, draft, key, current[key], "Açık kapı")
        catalog_raw = canonical_catalog_json(self.catalog)
        v2 = canonical_studio_project(story, language_catalog_raw=catalog_raw)
        combo = canonical_studio_project(story, language_catalog_raw=catalog_raw, language_expansion=part)
        value = json.loads(combo)
        self.assertEqual(value["format_version"], 3)
        self.assertEqual(value["language_catalog"], json.loads(v2)["language_catalog"])
        restored_story, restored_native, restored_catalog, restored_draft = parse_studio_project_with_language_expansion(combo)
        self.assertEqual((restored_catalog, restored_draft), (catalog_raw, part))
        self.assertEqual(combo, canonical_studio_project(restored_story, restored_native, restored_catalog,
                                                        language_expansion=restored_draft))
        self.assertEqual(parse_studio_project_with_language_expansion(v2)[3], None)
        require_no_language_expansion(None)
        with self.assertRaisesRegex(ValueError, "noch ein Entwurf"):
            require_no_language_expansion(restored_draft)
        with self.assertRaisesRegex(ValueError, "nicht aktivierte"):
            parse_studio_project_with_catalog(combo)
        with self.assertRaisesRegex(ValueError, "vorhandenen Katalog"):
            canonical_studio_project(story, language_expansion=part)

    def test_all_playable_studio_export_buttons_block_pending_language(self):
        import gradio
        from adventure_studio.studio_gradio import make_app

        draft = begin_language_expansion(self.catalog, self.current, "tr")
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        for name in ("export_scumm", "native_game", "native_inspection_game"):
            callback = callbacks[name]
            args = [None] * (len(callback.inputs) - 1) + [draft]
            with self.subTest(export=name), self.assertRaisesRegex(gradio.Error, "noch ein Entwurf"):
                callback.fn(*args)

    def test_draft_remains_bound_to_the_same_project_and_attachment(self):
        import gradio
        from tempfile import TemporaryDirectory
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.studio_language_catalog import current_source_texts
        from adventure_studio.studio_project import parse_studio_project_with_language_expansion
        from adventure_studio.studio_sequences import compose_story_project

        story = (Path(__file__).parents[1] / "examples" / "mini_story.json").read_text()
        native = compose_story_project(story)
        doc = parse_document(native)
        texts = current_source_texts(doc, story)
        base = new_language_catalog("de", ("en",))
        for key, source in texts.items():
            base = put_catalog_entry(base, texts, key, source, {"en": f"Saved {key}"})
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn for entry in make_app().fns.values()}
        with TemporaryDirectory() as work:
            path = str(Path(work) / "base.json")
            Path(path).write_text(canonical_catalog_json(base))
            created = callbacks["begin_expansion"](story, native, True, path, None, None, "tr")
            draft, owner = created[:2]
            self.assertEqual(owner, language_expansion_origin(doc.id, base))
            copied = Path(work) / "gradio-cache-copy.json"
            copied.write_bytes(Path(path).read_bytes())
            key = next(iter(texts))
            selection = callbacks["choose_expansion_line"](story, native, True, str(copied), draft, owner, key)[-1]
            saved = callbacks["save_expansion_line"](story, native, True, str(copied), draft, owner, key,
                                                      selection, "Yeni metin")[0]
            self.assertEqual(saved.lines[0].text, "Yeni metin")
            changed = put_catalog_entry(base, texts, key, texts[key], {"en": "Different previous translation"})
            Path(path).write_text(canonical_catalog_json(changed))
            with self.assertRaisesRegex(gradio.Error, "ursprünglichen Katalog"):
                callbacks["studio_download"](story, native, path, saved, owner)
            project_path = callbacks["studio_download"](story, native, str(copied), saved, owner)
            _, _, old_catalog, restored = parse_studio_project_with_language_expansion(Path(project_path).read_text())
            self.assertEqual((old_catalog, restored), (canonical_catalog_json(base), saved))

            duplicate = callbacks["choose_expansion_line"](story, native, True, str(copied), draft, owner,
                                                          key, selection)
            self.assertEqual(duplicate, tuple(gradio.skip() for _ in range(5)))
            old_snapshot = callbacks["choose"](story, native, True, str(copied), key)[1]
            with self.assertRaisesRegex(gradio.Error, "zuvor geöffneten Katalog"):
                callbacks["edit_entry"](story, native, True, str(copied), saved, ("foreign", "catalog"),
                                        "all", key, old_snapshot, "Updated translation")
            update, new_owner, *_ = callbacks["edit_entry"](
                story, native, True, str(copied), saved, owner, "all", key, old_snapshot, "Updated translation")
            self.assertFalse(update["interactive"])
            revised_path = update["value"]
            revised = put_catalog_entry(base, texts, key, texts[key], {"en": "Updated translation"})
            self.assertEqual(new_owner, language_expansion_origin(doc.id, revised))
            self.assertNotEqual(owner, new_owner)
            self.assertEqual(Path(revised_path).read_text(), canonical_catalog_json(revised))
            with self.assertRaisesRegex(gradio.Error, "zuvor geöffneten Katalog"):
                callbacks["choose_expansion_line"](story, native, True, revised_path, saved, owner, key)
            revised_project = callbacks["studio_download"](story, native, revised_path, saved, new_owner)
            _, _, revised_catalog, revised_draft = parse_studio_project_with_language_expansion(
                Path(revised_project).read_text())
            self.assertEqual((revised_catalog, revised_draft), (canonical_catalog_json(revised), saved))
