"""Contract for a tempo-independent, escapable action in the active score."""
import unittest

from test_native_music_position import NativeMusicPositionTests
from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.studio_sequences import sequence_step_fields, set_sequence_skippable

WAIT = "Auf Musikschlag warten"
KEY = "Control|Tool|Pull"


class NativeMusicWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        NativeMusicPositionTests.setUpClass()
        cls.tools = NativeMusicPositionTests()
        cls.raw = cls.tools.raw

    def test_wait_roundtrips_and_lets_the_next_action_follow_the_native_clock(self):
        raw = self.tools.append(self.raw, WAIT, 19)
        raw = self.tools.append(raw, "Warten", 7)
        seq = next(s for s in parse_document(raw).interaction_sequences
                   if (s.room, s.hotspot_id, s.verb) == ("Control", "Tool", "Pull"))
        self.assertEqual(seq.steps[-1], DelayStep(7))
        self.assertEqual(sequence_step_fields(raw, KEY, 0)[:5], (WAIT, None, None, None, 19))
        script = self.tools.compiled(raw)
        query = "imPlayerGetParam(ControlPosition, 7, 0)"
        self.assertIn(query, script)
        self.assertIn("breakScript();", script)
        self.assertNotIn("imPlayerJump(", script)
        self.assertNotIn("imPlayerScan(", script)

    def test_skipping_a_wait_never_resumes_or_restarts_the_music(self):
        raw = self.tools.append(self.raw, WAIT, 19)
        raw = set_sequence_skippable(raw, KEY, True)
        script = self.tools.compiled(raw)
        normal, override = script.split("} override {", 1)
        self.assertIn("imPlayerGetParam(ControlPosition, 7, 0)", normal)
        for command in ("imPlayerGetParam(", "imPlayerJump(", "imPlayerScan(", "startMusic("):
            self.assertNotIn(command, override)
