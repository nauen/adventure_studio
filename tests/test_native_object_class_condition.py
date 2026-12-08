"""Existing object classes can drive ordinary authored conditions."""
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_choices,
    sequence_condition_form, set_sequence_condition,
)

PANEL = ("LanternRoom", "Back4", "Push")
IDENTITY = "|".join(PANEL)
TARGET = "native:object-class:LightSwitch"


class NativeObjectClassConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(cls.raw, *PANEL, "Raumfarbe setzen", None, None, None,
                                        12, subtitle="#fa3060")

    def test_named_clickability_is_both_real_class_values_not_a_mirrored_state(self):
        raw = set_sequence_condition(self.raw, IDENTITY, f"{TARGET}:untouchable", 0)
        key = next(key for _, key in sequence_choices(raw) if key.startswith(IDENTITY + "|"))
        raw = duplicate_sequence_variant(raw, key, f"{TARGET}:clickable", 0)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertCountEqual([sequence_condition_form(doc, k)[:3]
                               for _,k in sequence_choices(raw) if k.startswith(IDENTITY + "|")],
                              [(f"{TARGET}:untouchable", 32, "=="), (f"{TARGET}:clickable", 32, "==")])
        room = next(room for room in doc.rooms if room.name == PANEL[0])
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes,
                                            room, inventory_rooms=doc.rooms)
        self.assertIn("isObjectOfClass(LightSwitch,[160])", code)
        self.assertIn("isObjectOfClass(LightSwitch,[32])", code)

    def test_general_class_validation_and_no_duplicate_class_truth(self):
        raw = set_sequence_condition(self.raw, IDENTITY, f"{TARGET}:has", 6)
        key = next(key for _, key in sequence_choices(raw) if key.startswith(IDENTITY + "|"))
        self.assertEqual(sequence_condition_form(parse_document(raw), key)[:3], (f"{TARGET}:has", 6, "=="))
        self.assertTrue(duplicate_sequence_variant(raw, key, f"{TARGET}:lacks", 6))
        with self.assertRaisesRegex(ValueError, "duplicate conditions"):
            duplicate_sequence_variant(raw, key, f"{TARGET}:has", 6)
        for target, bit in ((f"{TARGET}:has", 0), (f"{TARGET}:lacks", 33),
                            ("native:object-class:Wire:has", 6)):
            with self.subTest(target=target, bit=bit), self.assertRaisesRegex(ValueError, "Objektklasse|Raum"):
                set_sequence_condition(self.raw, IDENTITY, target, bit)
