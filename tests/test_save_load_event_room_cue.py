"""Preserve classic save/load script timing without a separate game menu."""

import unittest

from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis

SOURCE = """room ResRoom {
    script main (int bootParam) {
        VAR_INVENTORY_SCRIPT = inventoryHandler;
        startRoom(Service);
    }
}
"""


class SaveLoadEventRoomCueTest(unittest.TestCase):
    def test_existing_gamewide_routine_can_be_saved_for_either_phase(self):
        story, native, key = authored_diagnosis()
        for when in ("before", "after"):
            raw, kept = save_room_cue(native, "Service", key, "Wartungsdiagnose",
                                      save_load_trigger=when)
            self.assertEqual(key, kept)
            _, reopened = parse_studio_project(canonical_studio_project(story, raw))
            cue, = parse_document(reopened).room_cues
            self.assertEqual(cue.save_load_trigger, when)
            self.assertEqual(global_cue_symbol(cue), global_cue_symbol(parse_document(native).room_cues[0]))
            manual, _ = save_room_cue(raw, "Service", key, "Wartungsdiagnose", save_load_trigger="")
            self.assertNotIn('"save_load_trigger"', manual)

    def test_local_and_conflicting_automatic_choices_are_rejected(self):
        _, native, key = authored_diagnosis()
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Lokale Speicherreaktion", save_load_trigger="after")
        with self.assertRaisesRegex(ValueError, "Start"):
            save_room_cue(native, "Service", key, "Wartungsdiagnose",
                          save_load_trigger="before", start_on_inventory_update=True)
        with self.assertRaisesRegex(ValueError, "Speichern"):
            save_room_cue(native, "Service", key, "Wartungsdiagnose", save_load_trigger="success")

    def test_native_callbacks_are_independent_and_only_installed_when_used(self):
        from adventure_studio.scumm_bootstrap import inject_save_load_cues

        self.assertEqual(inject_save_load_cues(SOURCE, (), ()), SOURCE)
        before = ("Service::ASGlobalCue_GameCue1", ("ASGameVar_Saves",), 0)
        after = ("Control::ASGlobalCue_GameCue2", (), 3)
        source = inject_save_load_cues(SOURCE, (before,), (after,))
        self.assertIn("VAR_GUI_ENTRY_SCRIPT = ASBeforeSaveLoad;", source)
        self.assertIn("VAR_GUI_EXIT_SCRIPT = ASAfterSaveLoad;", source)
        self.assertIn("Service::ASGlobalCue_GameCue1(ASGameVar_Saves);", source)
        self.assertIn("startScript(3,Control::ASGlobalCue_GameCue2,[]);", source)
        self.assertNotIn("VAR_GUI_ENTRY_SCRIPT", inject_save_load_cues(SOURCE, (), (after,)))
        with self.assertRaisesRegex(ValueError, "save/load"):
            inject_save_load_cues(SOURCE.replace("int bootParam", "int unrecognized"), (before,), ())
