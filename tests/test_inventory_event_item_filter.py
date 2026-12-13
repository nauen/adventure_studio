"""One ordinary inventory trigger can listen for a specific pickup."""
from unittest import TestCase

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis


class InventoryEventItemFilterTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw, cls.cue = authored_diagnosis()

    def save(self, raw, target, *, on_inventory=True):
        return save_room_cue(raw, "Service", self.cue, "Wartungsdiagnose",
                             start_on_inventory_update=on_inventory,
                             inventory_update_item=target)[0]

    def test_cross_room_target_persists_and_can_return_to_any_item(self):
        raw = self.save(self.raw, "Control::Tool")
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        [cue] = parse_document(reopened).room_cues
        self.assertTrue(cue.start_on_inventory_update)
        self.assertEqual(cue.inventory_update_item, "Control::Tool")
        unfiltered = self.save(reopened, "")
        self.assertNotIn('"inventory_update_item"', unfiltered)
        self.assertTrue(parse_document(unfiltered).room_cues[0].start_on_inventory_update)

    def test_only_real_pickups_are_eligible_and_switching_trigger_clears_filter(self):
        for target in ("StatusPanel", "Control::Missing"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.save(self.raw, target)
        raw = self.save(self.raw, "Relay")
        manual, _ = save_room_cue(raw, "Service", self.cue, "Wartungsdiagnose",
                                  start_on_inventory_update=False)
        self.assertIsNone(parse_document(manual).room_cues[0].inventory_update_item)
