import unittest

from adventure_studio.scumm_room_trns import (
    read_classic_room_trns, room_trns_from_form, room_trns_source,
)


class RoomTRNSTest(unittest.TestCase):
    def test_explicit_zero_is_not_the_unset_compiler_default(self):
        for blank in ("", "  ", None):
            self.assertIsNone(room_trns_from_form(blank))
        self.assertEqual(room_trns_source(None),"")
        for value in (0, 18, 255):
            self.assertEqual(room_trns_from_form(f" {value} "),value)
            self.assertEqual(room_trns_source(value),f"    trans = {value};\n")
        for value in (True, -1, 256, 2.5):
            with self.subTest(value=value),self.assertRaises(ValueError):
                room_trns_source(value)
        for text in ("256", "-1", "2.5", "０", "18;image", 18):
            with self.subTest(text=text),self.assertRaises(ValueError):
                room_trns_from_form(text)

    def test_parses_only_the_classic_low_byte_metadata(self):
        header = b"TRNS\x00\x00\x00\x0a"
        for index in (0,18,255):
            self.assertEqual(read_classic_room_trns(header + bytes((index,0))),index)
        for data in (header, header+b"\x00\x01", b"OBIM"+header[4:]+b"\x00\x00",
                     header+b"\x00\x00"+header+b"\x00\x00"):
            with self.subTest(data=data),self.assertRaises(ValueError):
                read_classic_room_trns(data)

    def test_explicit_setting_cannot_apply_a_ticket_for_a_different_room(self):
        from adventure_studio.scumm_room_trns import review_room_trns, verify_room_trns_review

        pending = review_room_trns("current-revision","Harbor","18")
        self.assertEqual(verify_room_trns_review("current-revision","Harbor","18",pending),18)
        for args in (("current-revision","Workshop","18"),("new-revision","Harbor","18"),
                     ("current-revision","Harbor",""),("current-revision","Harbor","0")):
            with self.subTest(args=args),self.assertRaisesRegex(ValueError,"erneut prüfen"):
                verify_room_trns_review(*args,pending)
