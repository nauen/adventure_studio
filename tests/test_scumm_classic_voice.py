import unittest

from adventure_studio.scumm_classic_voice import ClassicVoiceResource


class ClassicVoiceSourceTest(unittest.TestCase):
    def test_scummc_voice_declarations_and_message_tags(self):
        voice = ClassicVoiceResource("ASLine", "Speech.voc", (0,42,94,143))
        self.assertEqual(voice.declaration(), 'voice ASLine = { "Speech.voc", 0, 42, 94, 143 };')
        self.assertEqual(voice.tag(), "%V{ASLine}")
        self.assertEqual(ClassicVoiceResource("ASLine", "Speech.voc", ()).declaration(),
                         'voice ASLine = { "Speech.voc" };')

    def test_native_guard_counts_sentinel_not_a_percentage(self):
        valid = tuple(range(61)) + (65534,)
        self.assertEqual(len(ClassicVoiceResource("ASLine","Speech.voc",valid).marks), 62)
        for marks in (tuple(range(63)), (65535,), (False,), (-1,), (2,1)):
            with self.subTest(marks=marks), self.assertRaises(ValueError):
                ClassicVoiceResource("ASLine","Speech.voc",marks)
        with self.assertRaises(ValueError):
            ClassicVoiceResource("ASLine","../Speech.voc",())
