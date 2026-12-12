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

    def test_selectors_refresh_after_assignment_not_after_a_redraw(self):
        from adventure_studio.scumm_localized_action_names import refresh_action_labels_after_language_change

        original = "    GameLanguage = 25701;\n    if(GameLanguage == 25701) redrawVerb();\n"
        self.assertEqual(refresh_action_labels_after_language_change(original, qualified=True),
                         "    GameLanguage = 25701;\n    ResRoom::ASRefreshActionLabels(0);\n"
                         "    if(GameLanguage == 25701) redrawVerb();\n")
        with self.assertRaisesRegex(ValueError, "Sprachwahl"):
            refresh_action_labels_after_language_change("    redrawVerb();\n")

    def test_refresh_updates_names_only_on_active_catalog_slots(self):
        from adventure_studio.scumm_localized_action_names import LocalizedActionSlots
        labels = LocalizedActionSlots(localized_action_names((self.verb, self.unbound), self.catalog))
        source, header = labels.install(
            "    // turn on all the verb for the interface\n"
            "        GameLanguage = 25701;\n        refreshLanguageVerbs();\n",
            "room ResRoom {\n}",
        )
        self.assertIn("GameLanguage = 25701;\n        ASRefreshActionLabels(0);", source)
        self.assertEqual(source.count("script ASRefreshActionLabels("), 1)
        self.assertIn("ASActionName_ASCustomVerb0 == 1", source)
        self.assertIn("setCurrentVerb(ASCustomVerb0);", source)
        self.assertIn('else setVerbName("Scan");', source)
        self.assertNotIn("initVerb(", source)
        self.assertNotIn("setVerbKey(", source)
        self.assertNotIn("setVerbOn(", source)
        self.assertNotIn(self.unbound.id, source + header)
        self.assertIn("script ASRefreshActionLabels(int action);", header)
        self.assertEqual(labels.override(self.verb.id), ("if(ASActionName_ASCustomVerb0) ASActionName_ASCustomVerb0 = 2;",))
        self.assertEqual(labels.removal({self.verb.id}), ("if(action == ASCustomVerb0) ASActionName_ASCustomVerb0 = 0;",))

    def test_saved_catalog_slot_is_refreshed_only_after_native_restore(self):
        from types import SimpleNamespace
        from adventure_studio.scumm_localized_action_names import LocalizedActionSlots
        from adventure_studio.scumm_verb_presentation import VerbSnapshotStep
        snap = VerbSnapshotStep("restore", (self.verb.id, self.unbound.id), 7)
        labels = LocalizedActionSlots(localized_action_names((self.verb,), self.catalog),
                                      (SimpleNamespace(steps=(snap,)),))
        result = snap.scummc("", action_labels=labels)
        self.assertLess(result.index("restoreVerbs(ASCustomVerb0"), result.index("ResRoom::ASRefreshActionLabels"))
        self.assertIn("== 1) ResRoom::ASRefreshActionLabels", result)
        self.assertNotIn("ASActionName_ASCustomVerb1", result)
