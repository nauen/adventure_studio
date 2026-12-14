"""Automatic story reaction to a real native inventory ownership update."""

import unittest

from adventure_studio.scumm_bootstrap import inject_inventory_cues
from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis

START = "startRoom(Service);"
HANDLER = "    script inventoryHandler(int obj) {\n        int i, count;\n"
SOURCE = f"{HANDLER}        obj = 0;\n    }}\nscript main(int bootParam) {{\n    {START}\n}}\n"
FIRST, SECOND = "Service::ASGlobalCue_GameCue1", "Control::ASGlobalCue_GameCue2"


class InventoryEventRoomCueTest(unittest.TestCase):
    def test_roundtrip_and_trigger_is_exclusively_gamewide(self):
        story, native, key = authored_diagnosis()
        initial = parse_document(native).room_cues[0]
        self.assertFalse(initial.start_on_inventory_update)
        raw, preserved = save_room_cue(native, "Service", key, "Wartungsdiagnose",
                                       start_on_inventory_update=True)
        self.assertEqual(preserved, key)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        cue, = parse_document(reopened).room_cues
        self.assertTrue(cue.start_on_inventory_update)
        self.assertEqual(cue.scope, "game")
        self.assertEqual(global_cue_symbol(cue), global_cue_symbol(initial))
        manual, _ = save_room_cue(raw, "Service", key, "Wartungsdiagnose",
                                  start_on_inventory_update=False)
        self.assertNotIn('"start_on_inventory_update"', manual)
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Lokale Reaktion", start_on_inventory_update=True)
        with self.assertRaisesRegex(ValueError, "Start"):
            save_room_cue(raw, "Service", key, "Wartungsdiagnose", start_on_game=True)

    def test_native_dispatch_is_deferred_and_excludes_redraws_and_bootstrap(self):
        self.assertEqual(inject_inventory_cues(SOURCE, "", "Service", ()), (SOURCE, ""))
        source, header = inject_inventory_cues(
            SOURCE, "", "Service", ((FIRST, ("ASGameVar_Count",), 0), (SECOND, (), 3))
        )
        self.assertIn("int ASInventoryCuesReady;", header)
        self.assertIn("ASInventoryCuesReady = 1;\n        " + START, source)
        self.assertLess(source.index("obj > 0"), source.index("obj = 0;"))
        self.assertIn("ASInventoryCuesReady && obj > 0", source)
        self.assertIn("!isScriptRunning(ASDispatchInventoryCues)", source)
        self.assertLess(source.index("breakScript();"), source.index(f"{FIRST}(ASGameVar_Count);"))
        self.assertIn(f"if (!isScriptRunning({FIRST})) {FIRST}(ASGameVar_Count);", source)
        self.assertIn(f"startScript(3,{SECOND},[]);", source)
        with self.assertRaisesRegex(ValueError, "Inventory"):
            inject_inventory_cues(SOURCE.replace(HANDLER, ""), "", "Service", ((FIRST, (), 0),))
