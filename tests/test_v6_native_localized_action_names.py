"""Compiler contract for exact catalogued captions of existing action slots."""
import unittest

from adventure_studio.localization import LanguageCatalog, LocalizedLine
from adventure_studio.scumm_custom_verbs import CustomVerb
from adventure_studio.scumm_localized_action_names import localized_action_names


class NativeLocalizedActionNamesTest(unittest.TestCase):
    def setUp(self):
        self.verb = CustomVerb("ASCustomVerb0", "Scan", 60, 192, key=ord("z"),
                               centered=True, catalog_key="action.ascustomverb0.label")
        self.unbound = CustomVerb("ASCustomVerb1", "Check", 160, 192)
        self.catalog = LanguageCatalog("en", ("de", "en"), (
            LocalizedLine("action.ascustomverb0.label", (("de", "Prüfen 100%"), ("en", "Scan"))),
        ))

    def test_only_bound_slot_gets_captions_using_actual_font_encoding(self):
        self.assertEqual(localized_action_names((self.verb, self.unbound), self.catalog), {
            self.verb.id: (
                'if(GameLanguage == 25701) setVerbName("Pr\\x80fen 100%%");',
                'else setVerbName("Scan");',
            ),
        })

    def test_no_catalog_needed_for_unchanged_project(self):
        self.assertEqual(localized_action_names((self.unbound,), None), {})

    def test_bound_caption_cannot_be_silently_emitted_in_only_one_language(self):
        for catalog in (None, LanguageCatalog("en", ("de", "en"), ())):
            with self.subTest(catalog=catalog), self.assertRaisesRegex(ValueError, "Scan"):
                localized_action_names((self.verb,), catalog)

    def test_export_rejects_stale_catalog_source_text(self):
        stale = LanguageCatalog("en", ("de", "en"), (
            LocalizedLine("action.ascustomverb0.label", (("de", "Prüfen"), ("en", "Old"))),
        ))
        with self.assertRaisesRegex(ValueError, "Scan"):
            localized_action_names((self.verb,), stale)
