"""Synchronize one independent cue with the actual native message channel."""
import unittest

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, edit_room_cue_action, save_room_cue
from test_room_exit_inline import source_for

LABEL = "Auf laufenden Dialog oder Meldung warten"


class RoomCueDialogueWaitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_global_puzzle_routine import authored_diagnosis
        cls.story, cls.original, _ = authored_diagnosis()

    def test_wait_round_trips_in_both_background_scopes(self):
        for scope in ("room", "game"):
            with self.subTest(scope=scope):
                raw, cue = save_room_cue(self.original, "Service", None, "Nach Dialog", scope=scope)
                raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind=LABEL)
                raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Spielvariable setzen",
                                           target_id="var:MessageDone", amount=1)
                saved = canonical_studio_project(self.story, raw)
                _, restored = parse_studio_project(saved)
                doc = parse_document(restored)
                selected = next(row for row in doc.room_cues if row.id == cue)
                self.assertEqual(len(selected.steps), 2)
                code = source_for(doc, "Service")
                self.assertEqual(code.count("waitForMessage();"),
                                 source_for(parse_document(self.original), "Service").count("waitForMessage();") + 1)
                self.assertRegex(code, r"waitForMessage\(\);\s+ASGameVar_MessageDone = 1;")

    def test_never_waits_in_a_stop_callback_or_inline_departure(self):
        raw, cue = save_room_cue(self.original, "Service", None, "Nach Dialog")
        with self.assertRaisesRegex(ValueError, "laufenden Hintergrundablauf"):
            edit_room_cue_action(raw, "Service", cue, "on_cancel", "append", kind=LABEL)
        raw, cue = save_room_cue(self.original, "Service", None, "Beim Wechsel", start_on_exit=True)
        with self.assertRaisesRegex(ValueError, "beim Verlassen sofort enden"):
            edit_room_cue_action(raw, "Service", cue, "steps", "append", kind=LABEL)
        with self.assertRaisesRegex(ValueError, "laufenden Hintergrundablauf"):
            append_sequence_step(self.original, "Service", "StatusPanel", "Close", LABEL, None, None, None, None)
