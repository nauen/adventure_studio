"""Named object properties use independent native classes from game start."""
from dataclasses import replace
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, author_object_starting_classes, create_object_class,
    sequence_step_fields, sequence_condition_form, sequence_choices, sequence_steps,
    named_object_class_action_target, named_object_class_condition_target, set_sequence_condition,
)


class NamedObjectClassesTest(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("NamedClasses", (scrolling_fixture(), destination_fixture())))

    def test_round_trip_and_one_native_list_preserves_pickup(self):
        raw, seal = create_object_class(self.raw, "  Pru\u0308fpflichtig ")
        raw, fragile = create_object_class(raw, "Zerbrechlich")
        raw = author_object_starting_classes(raw, "Harbor", "Key", [fragile, seal])
        raw = author_object_starting_classes(raw, "Cellar", "Stairs", [seal])
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(doc.object_classes[0].label, "Prüfpflichtig")
        harbor, cellar = doc.rooms
        self.assertIn(f"class ASInitialClass{seal} @{seal};", scummc_room_source(harbor))
        self.assertIn(f"class = {{ Pickable, ASInitialClass{seal}, ASInitialClass{fragile} }};",
                      scummc_room_source(harbor))
        self.assertIn(f"class = {{ ASInitialClass{seal} }};", scummc_room_source(cellar))
        self.assertNotIn(f"ASInitialClass{fragile}", scummc_room_source(cellar))
        cleared = author_object_starting_classes(raw, "Harbor", "Key", [])
        self.assertIn("class = { Pickable };", scummc_room_source(parse_document(cleared).rooms[0]))
        self.assertEqual(parse_document(cleared).rooms[1], cellar)

    def test_allocation_preserves_legacy_reads_and_writes(self):
        raw = append_sequence_step(self.raw, "Harbor", "Door", "Push",
                                   "Objektklasse setzen", None, None, "Door", 3)
        raw = set_sequence_condition(raw, "Harbor|Door|Push", "native:object-class:Key:has", 4)
        raw, slot = create_object_class(raw, "Prüfpflichtig")
        self.assertEqual(slot, 5)
        same, alias = create_object_class(raw, " PRÜFPFLICHTIG ")
        self.assertEqual((same, alias), (raw, slot))

    def test_same_named_property_is_restored_for_action_and_condition(self):
        raw, slot = create_object_class(self.raw, "Prüfpflichtig")
        action = named_object_class_action_target("Key", slot)
        raw = append_sequence_step(raw, "Harbor", "Door", "Push",
                                   "Objektklasse entfernen", None, None, action, None)
        condition = named_object_class_condition_target("native:object-class:Key:has", slot)
        raw = set_sequence_condition(raw, "Harbor|Door|Push", condition, None)
        model = parse_document(raw)
        seq, = model.interaction_sequences
        self.assertEqual(seq.steps[0].class_id, slot)
        self.assertEqual(seq.steps[0].hotspot_id, "Key")
        self.assertFalse(seq.steps[0].enabled)
        self.assertTrue(seq.condition_native.want)
        label, key = sequence_choices(raw)[0]
        self.assertIn("Key hat Prüfpflichtig", label)
        self.assertEqual(sequence_steps(raw, key), ("Objekt Key: Prüfpflichtig entfernen",))
        self.assertEqual(sequence_step_fields(raw, key, 0)[3], action)
        self.assertEqual(sequence_condition_form(model, key)[0], condition)
        with self.assertRaisesRegex(ValueError, "vorhandene Objekteigenschaft"):
            set_sequence_condition(raw, key, "native:object-class:Key:has@5", None)

    def test_invalid_assignments_and_memberships_rejected(self):
        raw, slot = create_object_class(self.raw, "Prüfpflichtig")
        for rooms, obj, slots in [("Harbor", "Key", [True]), ("Harbor", "Key", [slot, slot]),
                                  ("Harbor", "Key", [32]), ("Cellar", "Key", [slot])]:
            with self.subTest(obj=obj, slots=slots), self.assertRaises(ValueError):
                author_object_starting_classes(raw, rooms, obj, slots)
        payload = json.loads(raw)
        payload["object_classes"][0]["slot"] = 20
        with self.assertRaises(ValueError):
            parse_document(json.dumps(payload))
        payload = json.loads(raw)
        payload["rooms"][0]["hotspots"][0]["initial_object_classes"] = [19]
        with self.assertRaises(ValueError):
            parse_document(json.dumps(payload))

    def test_generated_class_symbol_avoids_same_room_object_id(self):
        raw, slot = create_object_class(self.raw, "Prüfpflichtig")
        room = parse_document(raw).rooms[1]
        hot = replace(room.hotspots[0], id=f"ASInitialClass{slot}", initial_object_classes=(slot,))
        source = scummc_room_source(replace(room, hotspots=(hot,)))
        self.assertIn(f"class ASInitialClass{slot}_ @{slot};", source)
        self.assertIn(f"class = {{ ASInitialClass{slot}_ }};", source)
