"""Lighthouse authors can branch on a moving room object's native hotspot."""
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

CASES = (
    (("LanternRoom", "LightSwitch", "Open"), "x", 208, "getObjectX"),
    (("LanternRoom", "LightSwitch", "Close"), "y", 112, "getObjectY"),
)


class NativeObjectPositionConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_native_anchor_comparisons_roundtrip_separately_and_exclude_carried_objects(self):
        raw = self.raw
        for panel, axis, threshold, _ in CASES:
            target = f"native:object-position-{axis}:LampCover"
            identity = "|".join(panel)
            raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None, None, 12,
                                       subtitle="#fa3060")
            raw = set_sequence_condition(raw, identity, target, threshold, "<")
            key = next(key for _, key in sequence_choices(raw) if key.startswith(identity + "|"))
            raw = duplicate_sequence_variant(raw, key, target, threshold, operator=">=")
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(room for room in doc.rooms if room.name == "LanternRoom")
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes,
                                            room, inventory_rooms=doc.rooms)
        for panel, axis, threshold, query in CASES:
            target = f"native:object-position-{axis}:LampCover"
            identity = "|".join(panel)
            self.assertCountEqual(
                [sequence_condition_form(doc, key)[:3] for _,key in sequence_choices(raw)
                 if key.startswith(identity + "|")],
                [(target, threshold, "<"), (target, threshold, ">=")])
            for operator in ("<", ">="):
                self.assertIn(f"(getObjectOwner(LampCover) == 0xF && {query}(LampCover) {operator} {threshold})",
                              code)

    def test_rejects_actor_or_remote_room_object_and_overlapping_boundary(self):
        panel, axis, threshold, _ = CASES[0]
        identity = "|".join(panel)
        target = f"native:object-position-{axis}:LampCover"
        raw = append_sequence_step(self.raw, *panel, "Raumfarbe setzen", None, None, None, 12,
                                   subtitle="#fa3060")
        for other in ("SpeakerHarborMaster", "Wire"):
            with self.subTest(other=other), self.assertRaisesRegex(ValueError, "Objekt.*Raum"):
                set_sequence_condition(raw, identity, f"native:object-position-x:{other}", 208, "<")
        raw = set_sequence_condition(raw, identity, target, threshold, "<=")
        key = next(key for _,key in sequence_choices(raw) if key.startswith(identity + "|"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            duplicate_sequence_variant(raw, key, target, threshold, operator=">=")
