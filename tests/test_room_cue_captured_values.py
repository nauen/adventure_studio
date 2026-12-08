"""Named cues keep the game values they read at the instant they start."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

CAPTURE = "Spielwert vom Ablaufstart übernehmen"


class RoomCueCapturedValuesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_selected_cue_captures_distinct_inputs_once_and_reopens(self):
        raw, cue = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Warten", amount=4)
        for source, target in (("ProbeInput", "ProbeResult"), ("ProbeOther", "ProbeOtherResult"),
                               ("ProbeInput", "ProbeAgain")):
            raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind=CAPTURE,
                                       source="var:" + source, target_id="var:" + target)
        for verb, level in (("Pull", 7), ("Open", 41)):
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Spielvariable setzen",
                                       None, None, "var:ProbeInput", level)
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_CUE_START,
                                       None, None, cue, None)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(raw, reopened)
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, room_cues=doc.room_cues)
        self.assertIn("local script ASRoomCue0(int ASCueInput0,int ASCueInput1)", source)
        self.assertIn("delaySeconds(4);\n        ASGameVar_ProbeResult = ASCueInput0;", source)
        self.assertIn("ASGameVar_ProbeOtherResult = ASCueInput1;", source)
        self.assertIn("ASGameVar_ProbeAgain = ASCueInput0;", source)
        self.assertEqual(source.count(
            "if (!isScriptRunning(ASRoomCue0)) ASRoomCue0(ASGameVar_ProbeInput,ASGameVar_ProbeOther);"), 2)

    def test_capture_is_not_available_without_a_running_cue_frame(self):
        raw, cue = save_room_cue(self.original, "Service", None, "Wartungsabfrage")
        with self.assertRaisesRegex(ValueError, "beim Stoppen"):
            edit_room_cue_action(raw, "Service", cue, "on_cancel", "append", kind=CAPTURE,
                                 source="var:ProbeInput", target_id="var:ProbeResult")
        with self.assertRaisesRegex(ValueError, "Hintergrundablauf"):
            append_sequence_step(raw, "Service", "StatusPanel", "Pull", CAPTURE,
                                 "var:ProbeInput", None, "var:ProbeResult", None)
