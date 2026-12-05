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

    def test_leading_zeroes_do_not_limit_the_native_value(self):
        for text, expected in (("0000", 0), ("0018", 18), ("000255", 255), ("0" * 5000 + "7", 7)):
            with self.subTest(length=len(text), expected=expected):
                self.assertEqual(room_trns_from_form(text), expected)
        for text in ("000256", "9" * 5000):
            with self.subTest(length=len(text)), self.assertRaisesRegex(ValueError, "0 bis 255"):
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

    def test_explicit_setting_survives_compact_studio_roundtrip_on_lighthouse(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from examples.build_lighthouse import EXAMPLE, author_project
        from adventure_studio.scumm_room_trns import author_room_trns
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from room_trns_roundtrip_contract import require_lossless_room_trns_roundtrip

        with TemporaryDirectory() as work:
            snapshot=author_project(EXAMPLE.read_text(),Path(work))
        story,raw=parse_studio_project(snapshot)
        self.assertEqual(canonical_studio_project(story,raw),snapshot)
        require_lossless_room_trns_roundtrip(story,raw,author_room_trns)

    def test_adopting_default_removes_only_the_explicit_room_byte(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from examples.build_lighthouse import EXAMPLE, author_project
        from adventure_studio.scumm_room_trns import author_room_trns
        from adventure_studio.studio_project import parse_studio_project

        with TemporaryDirectory() as work:
            _,raw=parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        explicit=author_room_trns(raw,"Harbor",0)
        self.assertNotEqual(explicit,raw)
        self.assertEqual(author_room_trns(explicit,"Harbor",None),raw)
        with self.assertRaisesRegex(ValueError,"vorhandenen Raum"):
            author_room_trns(raw,"unbekannt",18)
