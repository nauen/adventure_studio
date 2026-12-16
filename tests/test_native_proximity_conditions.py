"""The normal condition route preserves one pair and disjoint thresholds."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, duplicate_sequence_variant,
                                               sequence_choices, sequence_condition_form,
                                               set_sequence_condition)


class ProximityIntegrationTest(unittest.TestCase):
    def test_complementary_room_distances_are_authored_and_saved(self):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        selection = "native:actor-distance:SpeakerTechnician:object:Relay"
        exact_id = "Service|StatusPanel|Close"
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Raumfarbe setzen",
                                   None, None, None, 12, subtitle="#fa3060")
        raw = set_sequence_condition(raw, exact_id, selection, 64, "<=")
        near = next(key for _, key in sequence_choices(raw) if key.startswith(exact_id))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            duplicate_sequence_variant(raw, near, selection, 64, ">=")
        raw = duplicate_sequence_variant(raw, near, selection, 64, ">")
        scene = parse_document(raw)
        self.assertEqual(raw, canonical_json(scene))
        forms = [sequence_condition_form(scene, key)[:3]
                 for _, key in sequence_choices(raw) if key.startswith(exact_id)]
        self.assertCountEqual(forms, [(selection, 64, "<="), (selection, 64, ">")])
        room = next(area for area in scene.rooms if area.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                    scene.interaction_sequences, scene.actors, scene.costumes, room,
                    (*scene.sound_assets, *scene.device_sound_assets), inventory_rooms=scene.rooms)
        # Relay is defined after the panel; ScummC resolves names while parsing.
        panel = source.index("    object StatusPanel {")
        self.assertLess(panel, source.index("    object Relay {"))
        self.assertLess(source.index("    object Relay;"), panel)
        self.assertEqual(source.count("    object Relay;"), 1)
        self.assertIn("getObjectOwner(Relay) == 15", source)
        self.assertIn("getDistObjObj(SpeakerTechnician,Relay) >= 0", source)
        self.assertIn("getDistObjObj(SpeakerTechnician,Relay) <= 64", source)
        self.assertIn("getDistObjObj(SpeakerTechnician,Relay) > 64", source)
