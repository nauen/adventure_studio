"""One ordinary inventory trigger can listen for a specific pickup."""
from unittest import TestCase

from adventure_studio.scumm_bootstrap import inject_inventory_cues
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis
from test_inventory_event_room_cue import FIRST, SECOND, SOURCE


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

    def test_native_dispatches_are_filtered_before_redraw_without_a_last_item_slot(self):
        third = "Reactor::ASGlobalCue_GameCue3"
        source, header = inject_inventory_cues(
            SOURCE, "room Control;\nobject Control::Tool;\n", "Service",
            ((FIRST, (), 0), (SECOND, (), 0), (third, (), 0)),
            item_filters={SECOND: "Control::Tool", third: "Service::Relay"})
        self.assertIn("ASInventoryCuesReady && obj > 0 && !isScriptRunning(ASDispatchInventoryCues)", source)
        for index, name, item in ((1, SECOND, "Control::Tool"), (2, third, "Service::Relay")):
            prefix = f"ASInventoryCuesReady && obj == {item} && !isScriptRunning(ASDispatchInventoryCues{index})"
            self.assertBefore(prefix, "obj = 0;", source)
            self.assertRegex(source, rf"script ASDispatchInventoryCues{index}\(\) \{{\n\s+breakScript\(\);\n[^\n]*{name}")
        self.assertEqual(header.splitlines().count("object Control::Tool;"), 1)
        self.assertIn("object Service::Relay;", header)
        with self.assertRaisesRegex(ValueError, "Inventory"):
            inject_inventory_cues(SOURCE, "", "Service", ((FIRST, (), 0),),
                                  item_filters={FIRST: "bad;name"})

    def assertBefore(self, first, second, source):
        self.assertLess(source.index(first), source.index(second))
