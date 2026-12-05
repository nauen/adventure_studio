"""An ordinary interaction can react to actual possession, without a mirror flag."""
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_condition_fields,
    set_sequence_condition,
)

ACTION = "Harbor|Door|Pull"
WIRE = "native:inventory-possessed:Wire"
NOTE = "native:inventory-possessed:HarborNote"


class InventoryConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(original, "Harbor", "Door", "Pull",
                                       "Gesprochene Zeile", None, None, None, None,
                                       subtitle="Der Draht ist dabei.")

    def test_complementary_variants_roundtrip_and_export_the_actual_owner(self):
        raw = set_sequence_condition(self.raw, ACTION, WIRE, 1)
        key = f"{ACTION}|{WIRE}|1"
        self.assertEqual(sequence_condition_fields(raw, key), (WIRE, 1))
        raw = duplicate_sequence_variant(raw, key, WIRE, 0)
        self.assertEqual(sequence_condition_fields(raw, f"{ACTION}|{WIRE}|0"), (WIRE, 0))
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        harbor = next(r for r in doc.rooms if r.name == "Harbor")
        code = inject_interaction_sequences(
            scummc_room_source(harbor), harbor.name, doc.interaction_sequences,
            doc.actors, doc.costumes, harbor, inventory_rooms=doc.rooms)
        self.assertIn("if(getObjectOwner(Workshop::Wire) == VAR_EGO)", code)
        self.assertIn("if(getObjectOwner(Workshop::Wire) != VAR_EGO)", code)
        local = parse_document(set_sequence_condition(self.raw, ACTION, NOTE, 1))
        code = inject_interaction_sequences(
            scummc_room_source(harbor), harbor.name, local.interaction_sequences,
            local.actors, local.costumes, harbor, inventory_rooms=local.rooms)
        self.assertIn("getObjectOwner(HarborNote) == VAR_EGO", code)

    def test_reject_unknown_non_inventory_and_overlapping_variants(self):
        for item in ("Unknown", "LightSwitch", "Wire);stopMusic()", "Workshop::Wire"):
            with self.subTest(item=item), self.assertRaises(ValueError):
                set_sequence_condition(self.raw, ACTION, f"native:inventory-possessed:{item}", 1)
        raw = set_sequence_condition(self.raw, ACTION, WIRE, 1)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            duplicate_sequence_variant(raw, f"{ACTION}|{WIRE}|1", NOTE, 1)

    def test_keep_existing_combined_conditions_available(self):
        raw = set_sequence_condition(self.raw, ACTION, WIRE, 1,
                                     second_target="var:KnowsPurpose", second_value=1)
        doc = parse_document(raw)
        sequence = next(s for s in doc.interaction_sequences if s.verb == "Pull")
        self.assertEqual(sequence.condition_second_target, "var:KnowsPurpose")
