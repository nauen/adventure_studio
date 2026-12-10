"""NPC custody is an actual native winner, not a mirrored puzzle flag."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_native_predicates import native_predicate_source, native_predicate_target
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, duplicate_sequence_variant, set_sequence_condition


COUNT = "native:inventory-count:Ego"
HAS = "native:inventory-possessed:Relay"
ACT = "Service|StatusPanel|Close"


class InventoryCustodyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from examples.build_station import EXAMPLE, author_project
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Warten",
                                       None, None, None, 1)

    def predicate(self, target, value=1, operator="=="):
        result = set_sequence_condition(self.raw, ACT, target, value, operator)
        doc = parse_document(result)
        self.assertEqual(canonical_json(doc), result)
        seq, = (seq for seq in doc.interaction_sequences if
                (seq.room, seq.hotspot_id, seq.verb) == ("Service", "StatusPanel", "Close"))
        return doc, seq.condition_native

    def test_existing_ego_conditions_keep_their_saved_shape_and_export(self):
        for target, expected in ((COUNT, "getInventoryCount(VAR_EGO) == 1"),
                                 (HAS, "getObjectOwner(Relay) == VAR_EGO")):
            doc, p = self.predicate(target)
            self.assertEqual(native_predicate_target(p), target)
            self.assertEqual(native_predicate_source(p, (), actor_ids=(),
                                                     inventory_rooms=doc.rooms, room_name="Service"), expected)
            raw = json.loads(canonical_json(doc))
            entry, = [s for s in raw["interaction_sequences"] if s["room"] == "Service"
                      and s["hotspot_id"] == "StatusPanel" and s["verb"] == "Close"]
            self.assertNotIn("owner", entry["condition_native"])

    def test_npc_item_and_count_follow_actual_owner_even_from_another_room(self):
        for target, service, remote in (
            (COUNT + ":actor:SpeakerRobot", "getInventoryCount(SpeakerRobot) == 1",
             "getInventoryCount(SpeakerRobot) == 1"),
            (HAS + ":actor:SpeakerRobot", "getObjectOwner(Relay) == SpeakerRobot",
             "getObjectOwner(Service::Relay) == SpeakerRobot"),
        ):
            doc, p = self.predicate(target)
            self.assertEqual(native_predicate_target(p), target)
            for room, expected in (("Service", service), ("Reactor", remote)):
                self.assertEqual(native_predicate_source(p, (), actor_ids=(actor.id for actor in doc.actors),
                                                         inventory_rooms=doc.rooms, room_name=room), expected)

    def test_unknown_inventory_owner_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "vorhandene Figur"):
            self.predicate(COUNT + ":actor:Missing")

    def test_same_item_with_two_different_positive_owners_is_disjoint(self):
        actual = set_sequence_condition(self.raw, ACT, HAS, 1)
        next_variant = duplicate_sequence_variant(actual, ACT + "|" + HAS + "|1",
                                                  HAS + ":actor:SpeakerRobot", 1)
        parsed = parse_document(next_variant)
        self.assertEqual(sum(s.condition_native is not None for s in parsed.interaction_sequences
                             if (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Close")), 2)
