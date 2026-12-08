"""The regular rule editor can branch on a real room object's live action."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_condition_form, sequence_choices, set_sequence_condition


def source_fixture(seconds=4):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    return story, append_sequence_step(native, "Service", "AlarmPanel", "Pull", "Warten",
                                      None, None, None, seconds)


def rule(native, subject, state, message):
    native = append_sequence_step(native, "Service", "StatusPanel", "LookAt", "Raummeldung anzeigen",
                                  None, None, None, None, 120, 54, subtitle=message)
    return set_sequence_condition(native, "Service|StatusPanel|LookAt",
                                  f"native:room-object-script-running:{subject}:{state}", None)


class NativeObjectScriptRunningTest(unittest.TestCase):
    def test_running_and_stopped_are_distinct_roundtrip_branches(self):
        story, raw = source_fixture()
        raw = rule(raw, "AlarmPanel", "running", "MACHINE IS RUNNING")
        raw = rule(raw, "AlarmPanel", "stopped", "MACHINE IS STOPPED")
        _, native = parse_studio_project(canonical_studio_project(story, raw))
        document = parse_document(native)
        room = next(room for room in document.rooms if room.name == "Service")
        identities = [value for label, value in sequence_choices(native) if value.startswith("Service|StatusPanel|LookAt|native:")]
        values = {sequence_condition_form(document, key)[:3] for key in identities}
        self.assertEqual(values, {("native:room-object-script-running:AlarmPanel", n, "==") for n in (0, 1)})
        compiled = inject_interaction_sequences(scummc_room_source(room), room.name, document.interaction_sequences,
                                                document.actors, document.costumes, room, document.sound_assets,
                                                inventory_rooms=document.rooms)
        self.assertIn("isRoomScriptRunning(AlarmPanel) != 0", compiled)
        self.assertIn("isRoomScriptRunning(AlarmPanel) == 0", compiled)
        self.assertNotIn("isScriptRunning(AlarmPanel)", compiled)

    def test_rejects_nonexistent_or_foreign_targets(self):
        _story, raw = source_fixture()
        for subject in ("MissingObject", "CoolingPanel"):
            with self.subTest(subject=subject), self.assertRaisesRegex(ValueError, "Objekt aus diesem Raum"):
                rule(raw, subject, "running", "INVALID OBJECT")


if __name__ == "__main__":
    unittest.main()
