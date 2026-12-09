from unittest import TestCase

from adventure_studio.scumm_room_membership import (
    install_room_object_membership, room_object_membership_expression,
)


class RoomMembershipSource(TestCase):
    def test_reference_is_a_named_linked_object_without_a_free_room_operand(self):
        for symbol in ("Lamp", "Control::Lamp"):
            with self.subTest(symbol=symbol):
                yes = room_object_membership_expression(symbol, True)
                self.assertEqual(yes, f"ResRoom::ASRoomObjectLoaded({symbol})")
                self.assertEqual(room_object_membership_expression(symbol, False), "!" + yes)
        for malformed in ("123", "Lab;Lamp", "Lab::", "Lab::Lamp::Port"):
            with self.assertRaises(ValueError):
                room_object_membership_expression(malformed, True)

    def test_native_helper_cleans_up_and_restores_input_register_before_return(self):
        source, header = install_room_object_membership(
            "room ResRoom {\n    script main (int bootParam) {}\n}\n", "room ResRoom;\n")
        self.assertIn("ASRoomMembershipReturnSlot @254", source)
        self.assertIn("slot < actualObjects[0] && !found", source)
        self.assertEqual(source.count("getRoomObjects(VAR_ROOM)"), 1)
        self.assertLess(source.index("undim(actualObjects);"), source.index("VAR_KEYPRESS = previousKey;"))
        self.assertLess(source.index("VAR_KEYPRESS = previousKey;"), source.index("return found;"))
        self.assertIn("script ResRoom::ASRoomObjectLoaded;", header)
