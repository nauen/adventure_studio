"""A Leuchtturm author can lend a real inventory item and get it back."""
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from adventure_studio.scumm_project import canonical_json, parse_document


class InventoryHandoffAcceptance(unittest.TestCase):
    def test_regular_authoring_round_trip_preserves_both_handoffs(self):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(
            raw, "Harbor", "HarborMaster", "Push",
            "Gegenstand an Figur geben", "SpeakerHarborMaster", None, "Workshop::Wire", None,
        )
        raw = append_sequence_step(
            raw, "Harbor", "HarborMaster", "Pull",
            "Gegenstand von Figur zurückholen", "SpeakerHarborMaster", None, "Workshop::Wire", None,
        )
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        by_verb = {seq.verb: seq for seq in doc.interaction_sequences
                   if seq.room == "Harbor" and seq.hotspot_id == "HarborMaster"}
        self.assertIn("TalkTo", by_verb)
        self.assertEqual(len(by_verb["Push"].steps), 1)
        self.assertEqual(len(by_verb["Pull"].steps), 1)
        harbor = next(room for room in doc.rooms if room.name == "Harbor")
        code = inject_interaction_sequences(
            scummc_room_source(harbor), harbor.name, doc.interaction_sequences,
            doc.actors, doc.costumes, harbor, inventory_rooms=doc.rooms)
        for previous, recipient in (("VAR_EGO", "SpeakerHarborMaster"),
                                    ("SpeakerHarborMaster", "VAR_EGO")):
            item = "Workshop::Wire"
            self.assertRegex(code, rf"getObjectOwner\({item}\)\s*==\s*{previous}\b")
            self.assertRegex(code, rf"setObjectOwner\({item},\s*{recipient}\)")

    def test_rejects_non_inventory_objects_and_missing_actors(self):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        for actor, item in (("SpeakerHarborMaster", "Workshop::Back2"),
                            ("NotAnActor", "Workshop::Wire"),
                            (None, "Workshop::Wire"),
                            ("SpeakerHarborMaster", "Harbor::HarborMaster")):
            with self.subTest(actor=actor, item=item), self.assertRaisesRegex(ValueError, "Inventory handoff"):
                append_sequence_step(raw, "Harbor", "HarborMaster", "Push",
                                     "Gegenstand an Figur geben", actor, None, item, None)
