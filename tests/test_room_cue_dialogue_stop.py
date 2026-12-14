"""One authored cue can dismiss the currently active classic v6 message."""
import unittest

from adventure_studio.scumm_frame_wait import DIALOGUE_STOP_KIND, StopActiveMessage
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from test_room_exit_inline import source_for


class RoomCueDialogueStopTest(unittest.TestCase):
    def test_normal_cue_and_cancellation_can_stop_without_waiting(self):
        from test_global_puzzle_routine import authored_diagnosis
        story, original, _ = authored_diagnosis()
        for scope, section in (("room", "steps"), ("game", "steps"), ("room", "on_cancel")):
            with self.subTest(scope=scope, section=section):
                raw, cue = save_room_cue(original, "Service", None, "Ansage abbrechen", scope=scope)
                raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Spielvariable setzen",
                                           target_id="var:Abort", amount=1)
                raw = edit_room_cue_action(raw, "Service", cue, section, "append", kind=DIALOGUE_STOP_KIND)
                _, restored = parse_studio_project(canonical_studio_project(story, raw))
                doc = parse_document(restored)
                selected = next(row for row in doc.room_cues if row.id == cue)
                self.assertEqual(getattr(selected, section)[-1], StopActiveMessage())
                original_code = source_for(parse_document(original), "Service")
                code = source_for(doc, "Service")
                self.assertEqual(code.count("stopTalking();"), original_code.count("stopTalking();") + 1)
                self.assertEqual(code.count("waitForMessage();"), original_code.count("waitForMessage();"))
