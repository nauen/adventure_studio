"""Room-entry and room-exit effects occupy distinct bytes of v6 screenEffect."""
import unittest


class RoomTransitionTests(unittest.TestCase):
    def module(self):
        try:
            from adventure_studio import scumm_room_transitions
        except ImportError:
            self.fail("Studio cannot express the independent v6 room transition effects")
        return scumm_room_transitions

    def test_incoming_is_low_byte_and_outgoing_is_high_byte(self):
        m = self.module()
        self.assertEqual(m.room_transition_argument(128, 129), 0x8180)
        self.assertEqual(m.room_transition_argument(133, 0), 133)
        self.assertEqual(m.room_transition_argument(0, 135), 0x8700)

    def test_scroll_is_a_native_incoming_effect_not_a_fade_out(self):
        m = self.module()
        for code in (130, 131, 132, 133):
            with self.subTest(code=code):
                self.assertEqual(m.room_transition_argument(code, 1), 256 + code)
                with self.assertRaisesRegex(ValueError, "Ausblenden"):
                    m.room_transition_argument(1, code)

    def test_zero_operand_has_its_own_meaning_and_not_a_configured_pair(self):
        m = self.module()
        with self.assertRaisesRegex(ValueError, "screenEffect"):
            m.room_transition_argument(0, 0)
        with self.assertRaises(ValueError):
            m.room_transition_argument(True, 129)
        for fail in (7, 127, 136, -1):
            with self.subTest(fail=fail), self.assertRaises(ValueError):
                m.room_transition_argument(fail, 129)


    def test_choice_labels_only_offer_native_effects_for_the_selected_side(self):
        m = self.module()
        entry = dict((code, label) for label, code in m.room_transition_choices(incoming=True))
        exit_effect = dict((code, label) for label, code in m.room_transition_choices(incoming=False))
        self.assertIn("rechts", entry[130])
        self.assertIn("oben", entry[133])
        self.assertEqual(set(entry) - set(exit_effect), {130, 131, 132, 133})
        self.assertIn(129, exit_effect)
