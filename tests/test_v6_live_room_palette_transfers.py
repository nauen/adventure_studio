"""Palette moves read the live source slot and remain ordered in exports."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from lighthouse_palette_transition_scenario import OBJECT, ROOM, VERB, fixture


class TestLiveRoomPaletteTransfers(TestCase):
    def test_existing_palette_workflow_compiles_copy_source_first_and_swap(self):
        _, raw, _ = fixture()
        raw = append_sequence_step(raw, ROOM, OBJECT, VERB, "Raumfarbe kopieren", None, None, None, None, 6, 8)
        raw = append_sequence_step(raw, ROOM, OBJECT, VERB, "Raumfarben tauschen", None, None, None, None, 8, 1)
        self.assertEqual(sequence_step_fields(raw, f"{ROOM}|{OBJECT}|{VERB}", 4)[5:7], (6, 8))
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        normal, marker, override = emitted.partition("} override {")
        self.assertTrue(marker)
        self.assertIn("ASCommittedSteps = 0;", normal)
        self.assertIn("copyColor(6,8);", normal)
        self.assertIn("swapColors(8,1);", normal)
        self.assertLess(normal.index("copyColor(6,8);"), normal.index("swapColors(8,1);"))
        self.assertRegex(normal, r"swapColors\(8,1\);\s+ASCommittedSteps = 4;")
        self.assertRegex(override, r"if \(ASCommittedSteps < 4\) \{\s+swapColors\(8,1\);")
        self.assertEqual(override.count("swapColors(8,1);"), 1)
