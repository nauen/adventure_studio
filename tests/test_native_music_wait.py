"""Contract for a tempo-independent, escapable action in the active score."""
import unittest

import test_native_music_position as position
from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.studio_sequences import sequence_step_fields, set_sequence_skippable

WAIT = "Auf Musikschlag warten"
KEY = "Control|Tool|Pull"


class NativeMusicWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        position.NativeMusicPositionTests.setUpClass()
        cls.tools = position.NativeMusicPositionTests()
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
        self.assertIn(query + ";\n                soundKludge([-1]);\n                ASMusicWaitBeat = VAR_SOUNDRESULT;", script)
        self.assertIn("ASMusicWaitBeat <= 0", script)
        self.assertIn("ASMusicWaitBeat < ASMusicPreviousBeat", script)
        self.assertIn("ASMusicWaitBeat == 19 && VAR_SOUNDRESULT >= 0", script)
        self.assertIn("breakScript();", script)
        self.assertNotIn("imPlayerJump(", script)
        self.assertNotIn("imPlayerScan(", script)

    def test_skipping_a_wait_never_resumes_or_restarts_the_music(self):
        raw = self.tools.append(self.raw, WAIT, 19)
        raw = set_sequence_skippable(raw, KEY, True)
        script = self.tools.compiled(raw)
        case = script.split("case Pull:", 1)[1].split("case LookAt:", 1)[0]
        self.assertIn("try {", case)
        self.assertIn("imPlayerGetParam(ControlPosition, 7, 0)", case)
        self.assertNotIn("} override {", case)
        for command in ("imPlayerJump(", "imPlayerScan(", "startMusic("):
            self.assertNotIn(command, case)

    def test_wait_does_not_overwrite_pending_jump_on_escape(self):
        raw = self.tools.append(self.raw, position.JUMP, 11)
        raw = self.tools.append(raw, WAIT, 19)
        raw = set_sequence_skippable(raw, KEY, True)
        script = self.tools.compiled(raw)
        normal, override = script.split("} override {", 1)
        self.assertIn("ASMusicPositionDone = 1;", normal)
        self.assertIn("imPlayerJump(ControlPosition, 0, 11, 0);", override)
        self.assertNotIn("imPlayerGetParam(", override)
