"""Focused RED contract for waiting on a named Station 7 room sequence."""
from pathlib import Path
import tempfile
import unittest

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, remove_room_cue, save_room_cue,
    sequence_step_fields, sequence_steps,
)
from examples.build_station import EXAMPLE, author_project

WAIT = "Auf Hintergrundablauf warten"
PANEL = ("Service", "StatusPanel", "Close")
IDENTITY = "|".join(PANEL)


class NativeWaitRoomCueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, cls.cue = save_room_cue(raw, "Service", None, "Warnsignal")
        raw, cls.other = save_room_cue(raw, "Service", None, "Relais")
        cls.raw = edit_room_cue_action(raw, "Service", cls.cue, "steps", "append", kind="Warten", amount=2)

    def test_wait_keeps_the_correct_cue_when_its_name_changes(self):
        raw = append_sequence_step(self.raw, *PANEL, WAIT, None, None, self.cue, 4)
        raw, same_cue = save_room_cue(raw, "Service", self.cue, "Evakuierungssignal")
        self.assertEqual(same_cue, self.cue)
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertEqual(sequence_step_fields(native, IDENTITY, 0)[:5],
                         (WAIT, None, None, self.cue, 4))
        self.assertIn("Evakuierungssignal", sequence_steps(native, IDENTITY)[0])
        self.assertNotIn("Relais", sequence_steps(native, IDENTITY)[0])
        with self.assertRaisesRegex(ValueError, "Evakuierungssignal.*StatusPanel / Close"):
            remove_room_cue(native, "Service", self.cue)
        remove_room_cue(native, "Service", self.other)
