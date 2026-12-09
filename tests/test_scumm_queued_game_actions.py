from unittest import TestCase

from adventure_studio.scumm_queued_game_actions import QueuedGameActionStep


class QueuedGameActions(TestCase):
    def test_wait_and_stop_emit_distinct_native_commands(self):
        self.assertEqual(QueuedGameActionStep("wait").scummc("    "), "    waitForSentence();\n")
        self.assertEqual(QueuedGameActionStep("stop").scummc("    "), "    stopSentence();\n")

    def test_a_raw_command_is_not_an_author_operand(self):
        for unknown in ("", "startScript", "stopSentence()", None):
            with self.assertRaises(ValueError):
                QueuedGameActionStep(unknown)
