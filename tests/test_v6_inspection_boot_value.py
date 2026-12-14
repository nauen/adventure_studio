"""One real boot-script argument belongs to a separate test run, not the game."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step
from adventure_studio.scumm_native_inspection import (
    diagnostic_boot_value, inject_diagnostic_boot_value,
)


class InspectionBootValueTest(TestCase):
    def setUp(self):
        raw = canonical_json(GameDocument("Repair", (scrolling_fixture(), destination_fixture())))
        self.doc = parse_document(append_sequence_step(
            raw, "Harbor", "Key", "Close", "Spielvariable setzen",
            None, None, "var:WorkshopMode", 1))

    def test_preset_uses_the_native_argument_before_room_entry(self):
        options = diagnostic_boot_value(self.doc, ("WorkshopMode", 17), native_inspection=True)
        self.assertEqual(options, ("WorkshopMode", 17))
        source = ("script main (int bootParam) {\n"
                  "        setup();\n"
                  "        startRoom(Harbor);\n"
                  "        ASGlobalCue_Setup();\n"
                  "    }")
        edited = inject_diagnostic_boot_value(source, "Harbor", options[0])
        self.assertEqual(edited.replace("ASGameVar_WorkshopMode = bootParam;\n        ", ""), source)
        self.assertLess(edited.index("= bootParam;"), edited.index("startRoom(Harbor);"))
        self.assertLess(edited.index("startRoom(Harbor);"), edited.index("ASGlobalCue_Setup();"))
        self.assertEqual(inject_diagnostic_boot_value(source, "Harbor", None), source)

    def test_requires_existing_scalar_and_signed_word_in_a_test_export(self):
        for option in (("Unknown", 1), ("WorkshopMode", True), ("WorkshopMode", 32768),
                       ("WorkshopMode", -32769), ("WorkshopMode", 2.5), ("", 1)):
            with self.subTest(option=option), self.assertRaises(ValueError):
                diagnostic_boot_value(self.doc, option, native_inspection=True)
        with self.assertRaisesRegex(ValueError, "Testspiel"):
            diagnostic_boot_value(self.doc, ("WorkshopMode", 17), native_inspection=None)
        self.assertEqual(diagnostic_boot_value(self.doc, ("WorkshopMode", -32768), True), ("WorkshopMode", -32768))
        self.assertIsNone(diagnostic_boot_value(self.doc, None, None))
        with self.assertRaisesRegex(ValueError, "Start"):
            inject_diagnostic_boot_value("startRoom(Harbor);", "Harbor", "WorkshopMode")
