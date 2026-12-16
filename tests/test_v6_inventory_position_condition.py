"""Quest alternatives use native ordered inventory, not mirrored counters."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_native_predicates import (
    EMPTY_INVENTORY_POSITION, INVENTORY_POSITION_PREFIX, native_predicate_source,
)
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_condition_form, set_sequence_condition,
)
from examples.build_lighthouse import EXAMPLE, author_project

ACTION = "Harbor|Door|Pull"
WIRE = INVENTORY_POSITION_PREFIX + "Wire"
EMPTY = INVENTORY_POSITION_PREFIX + EMPTY_INVENTORY_POSITION


class InventoryPositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(original, "Harbor", "Door", "Pull", "Raummeldung anzeigen",
                                       None, None, None, None, 100, 25, subtitle="Der richtige Gegenstand liegt zuerst.")

    def test_exact_slot_and_its_complement_keep_identity_and_use_native_first_position(self):
        raw = set_sequence_condition(self.raw, ACTION, WIRE, 1)
        identity = f"{ACTION}|{WIRE}|1|=="
        raw = duplicate_sequence_variant(raw, identity, WIRE, 1, "!=")
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_condition_form(doc, identity)[:3], (WIRE, 1, "=="))
        self.assertEqual(sequence_condition_form(doc, f"{ACTION}|{WIRE}|1|!=")[:3], (WIRE, 1, "!="))
        harbor = next(r for r in doc.rooms if r.name == "Harbor")
        code = inject_interaction_sequences(scummc_room_source(harbor), harbor.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, harbor, inventory_rooms=doc.rooms)
        self.assertIn("findInventory(VAR_EGO,1) == Workshop::Wire", code)
        self.assertIn("findInventory(VAR_EGO,1) != Workshop::Wire", code)

    def test_empty_and_another_named_item_for_same_position_are_disjoint(self):
        raw = set_sequence_condition(self.raw, ACTION, WIRE, 1)
        raw = duplicate_sequence_variant(raw, f"{ACTION}|{WIRE}|1|==", EMPTY, 1)
        doc = parse_document(raw)
        empty = next(row.condition_native for row in doc.interaction_sequences
                     if row.condition_native and row.condition_native.subject == EMPTY_INVENTORY_POSITION)
        self.assertEqual(native_predicate_source(empty, (), inventory_rooms=doc.rooms, room_name="Harbor"),
                         "findInventory(VAR_EGO,1) == 0")
        with self.assertRaisesRegex(ValueError, "duplicate conditions"):
            duplicate_sequence_variant(raw, f"{ACTION}|{WIRE}|1|==", WIRE, 1)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            duplicate_sequence_variant(raw, f"{ACTION}|{WIRE}|1|==", EMPTY, 1, "!=")

    def test_invalid_position_comparison_target_and_unknown_custodian_are_rejected(self):
        for item, number, op in ((WIRE, 0, "=="), (WIRE, 32768, "=="), (WIRE, 3, "<"),
                                 (INVENTORY_POSITION_PREFIX + "LightSwitch", 1, "=="),
                                 (WIRE + ":actor:NotThere", 2, "==")):
            with self.subTest(item=item, number=number, operator=op), self.assertRaises(ValueError):
                set_sequence_condition(self.raw, ACTION, item, number, op)

    def test_owner_uses_its_own_order_instead_of_the_active_players_slots(self):
        from test_v6_inventory_custody_conditions import InventoryCustodyTest
        InventoryCustodyTest.setUpClass()
        doc, predicate = InventoryCustodyTest().predicate(INVENTORY_POSITION_PREFIX + "Relay:actor:SpeakerRobot", 2)
        self.assertEqual(native_predicate_source(predicate, (), actor_ids=(actor.id for actor in doc.actors),
                                                 inventory_rooms=doc.rooms, room_name="Reactor"),
                         "findInventory(SpeakerRobot,2) == Service::Relay")
