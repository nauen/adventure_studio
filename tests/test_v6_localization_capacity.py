"""Small RED probe: valid voice catalogs must reach the native language menu."""
import unittest

from adventure_studio.localization import LanguageCatalog, LocalizedLine, validate_catalog
from adventure_studio.scumm_bootstrap import inject_language_keys, inject_screen_language_verbs


# The same upstream insertion hooks as the existing five-language control.
SOURCE = (
    "script keyboardHandler(int key) {\n        switch(key) {\n        }\n    }\n"
    "        setupActors();\n        setupVerbs();\n"
    "        dimInt(invObj,8);\n"
    "    // turn on all the verb for the interface\n"
    "        verbsOn = !!show;\n"
    "        // A verb was clicked\n"
    "                altVerb = alt;\n"
)
HEADER = "// Dialog string list\n// The inventory arrows\n"
LANGUAGES = ("cs", "da", "de", "en", "es", "fi", "fr", "hu", "it", "nl", "no", "pl", "pt", "ro", "sk", "sv", "tr")


class LocalizationCapacityTests(unittest.TestCase):
    def test_numeric_shortcuts_do_not_reject_a_wider_visual_catalog(self):
        catalog = LanguageCatalog("en", LANGUAGES, (
            LocalizedLine("probe", tuple((language, f"Sound {language}") for language in LANGUAGES)),
        ))
        source, _ = inject_language_keys(SOURCE, HEADER, catalog)
        for key in range(1, 10):
            self.assertIn(f"case '{key}':", source)
        self.assertNotIn("case '10':", source)
        self.assertIn(f"GameLanguage = {int.from_bytes(b'en', 'big')};", source)

    def test_valid_catalog_can_offer_each_language_in_the_native_menu(self):
        for count in (5, 6, 10, 16, 17):
            with self.subTest(count=count):
                languages = LANGUAGES[:count]
                catalog = LanguageCatalog("en", languages, (
                    LocalizedLine("probe", tuple((language, f"Sound {language}") for language in languages)),
                ))
                validate_catalog(catalog)
                source, header = inject_language_keys(SOURCE, HEADER, catalog)
                source, header = inject_screen_language_verbs(source, header, catalog)
                self.assertNotIn("case '10':", source)
                if count <= 5:
                    self.assertNotIn("LanguagePage", header)
                else:
                    self.assertEqual(header.count("verb LanguageSlot"), 4)
                    self.assertEqual(header.count("verb LanguageNext"), 1)
                    self.assertEqual(source.count("switch(LanguagePage)"), 2)
                    self.assertIn(f"if(LanguagePage == {(count - 1) // 4}) LanguagePage = 0;", source)
                    if count % 4:
                        self.assertIn("setCurrentVerb(LanguageSlot3);\n            setVerbOff();", source)
                    next_click = source.split("if(cmd == LanguageNext)", 1)[1].split("switch(LanguagePage)", 1)[0]
                    self.assertNotIn("GameLanguage =", next_click)
                for language in languages:
                    code = int.from_bytes(language.encode("ascii"), "big")
                    self.assertIn(f'"{language.upper()}"', source)
                    self.assertIn(f"GameLanguage = {code};", source)

