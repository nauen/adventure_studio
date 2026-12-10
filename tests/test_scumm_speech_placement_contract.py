from unittest import TestCase

from adventure_studio.scumm_speech_placement import SpeechPlacement, positioned_speech_commands


class SpeechPlacementTest(TestCase):
    def test_explicit_actor_uses_native_parser_and_clean_return(self):
        self.assertEqual(positioned_speech_commands(SpeechPlacement(120, 45, "center"), "Guide", '"Relais bereit"'), (
            "actorPrintBegin(Guide);", "actorPrintAt(120,45);", "actorPrintCenter();",
            'actorPrint("Relais bereit");', "waitForMessage();", "egoPrintBegin();"))

    def test_player_and_thought_keep_native_meaning_of_position(self):
        commands = positioned_speech_commands(SpeechPlacement(0, -4, "left", 257), None, '"HINWEIS"', thought=True)
        self.assertEqual(commands[:5], ("egoPrintBegin();", "actorPrintAt(0,-4);", "actorPrintLeft();",
                                         "actorPrintClipped(257);", "actorPrintMumble();"))
        self.assertNotIn("actorPrintOverhead();", commands)
        self.assertFalse(any("Color" in line for line in commands))

    def test_classic_voice_prefix_is_not_rewritten(self):
        tagged = r'"%t{VoiceA}" "Speichern"'
        commands = positioned_speech_commands(SpeechPlacement(10, 30), "Guide", tagged)
        self.assertIn(f"actorPrint({tagged});", commands)
        self.assertNotIn("actorPrintMumble();", commands)

    def test_rejects_bad_coordinates_and_symbol(self):
        for x in (None, True, 1.5, 32768):
            with self.assertRaises(ValueError):
                SpeechPlacement(x, 0)
        with self.assertRaises(ValueError):
            positioned_speech_commands(SpeechPlacement(1, 2), "bad();", '"Hello"')
