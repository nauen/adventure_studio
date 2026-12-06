"""Focused RED contract for waiting on a named Station 7 room sequence."""
from pathlib import Path
import re
import tempfile
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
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


    def test_native_wait_checks_the_chosen_script_without_stopping_either_cue(self):
        raw = edit_room_cue_action(self.raw, "Service", self.other, "steps",
                                   "append", kind="Warten", amount=8)
        raw = append_sequence_step(raw, *PANEL, WAIT, None, None, self.cue, 4)
        raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 9,
                                   subtitle="#ff4466")
        project = parse_document(raw)
        service = next(room for room in project.rooms if room.name == "Service")
        source = inject_interaction_sequences(
            scummc_room_source(service), service.name, project.interaction_sequences,
            project.actors, project.costumes, service, project.sound_assets,
            inventory_rooms=project.rooms, room_cues=project.room_cues,
        )
        calls = dict((int(delay), name) for name, delay in
                     re.findall(r"local script (ASRoomCue\w*)\(\)\s*\{\s*delaySeconds\((2|8)\);", source))
        self.assertEqual(set(calls), {2, 8})
        status = source.split("object StatusPanel {", 1)[1]
        close = status.split("case Close:", 1)[1].split("case ", 1)[0]
        self.assertIn(f"isScriptRunning({calls[2]})", close)
        self.assertNotIn(f"isScriptRunning({calls[8]})", close)
        self.assertNotIn("stopScript(", close)
        self.assertIn("VAR_TIMER", close)
        self.assertLess(close.index("breakScript();"), close.index("setRoomColor("))
