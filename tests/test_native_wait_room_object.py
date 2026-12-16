"""Wait for another room object's action, without stopping it."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_native_object_script_running import source_fixture

KIND = "Auf Objektablauf warten"
PATH = "Service|StatusPanel|Open"


def wait_step(raw, object_id="AlarmPanel", maximum=7):
    return append_sequence_step(raw, "Service", "StatusPanel", "Open", KIND,
                                None, None, object_id, maximum)


class NativeWaitRoomObjectTest(unittest.TestCase):
    def test_roundtrip_compiles_true_native_activity_and_deadline(self):
        story, raw = source_fixture()
        raw = wait_step(raw)
        _, raw = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(raw, PATH, 0)
        self.assertEqual((fields[0], fields[3], fields[4]), (KIND, "AlarmPanel", 7))
        document = parse_document(raw)
        room = next(room for room in document.rooms if room.name == "Service")
        compiled = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                document.interaction_sequences, document.actors,
                                                document.costumes, room, document.sound_assets,
                                                inventory_rooms=document.rooms)
        self.assertEqual(compiled.count("int ASAnimationWaitLeft;"), 1)
        self.assertIn("ASAnimationWaitLeft = 7 * 60;", compiled)
        self.assertIn("while (ASAnimationWaitLeft > 0 && isRoomScriptRunning(AlarmPanel))", compiled)
        self.assertIn("ASAnimationWaitLeft -= VAR_TIMER;", compiled)
        self.assertNotIn("stopObjectScript(AlarmPanel)", compiled)

    def test_bad_target_or_deadline_is_rejected(self):
        _, raw = source_fixture()
        for target in ("StatusPanel", "CoolingPanel", "Missing"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "anderes Objekt"):
                wait_step(raw, target)
        for seconds in (None, True, 0, 0.5, 32768):
            with self.subTest(seconds=seconds), self.assertRaisesRegex(ValueError, "Wartezeit"):
                wait_step(raw, maximum=seconds)


if __name__ == "__main__":
    unittest.main()
