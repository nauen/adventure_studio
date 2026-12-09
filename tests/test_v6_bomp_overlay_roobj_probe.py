from struct import pack
import unittest

from adventure_studio.scumm_binary import parse_chunks
from prepare_v6_bomp_overlay_roobj import _chunk, _payload, bomp_chunk, graft_room_image


class BompOverlayRoomProbe(unittest.TestCase):
    def test_literal_packet_split_and_transparent_index(self):
        first = bytes(range(128))
        data = bomp_chunk(130, 1, first + b"\xff\x05")
        self.assertEqual(data[8:18], pack("<5H", 0, 130, 1, 0, 0))
        self.assertEqual(data[18:], pack("<H", 132) + b"\xfe" + first + b"\x02\xff\x05")

    def test_prelink_patch_only_inserts_one_image_sibling_and_keeps_other_chunks(self):
        def obj(rid):
            return _chunk("obim", _chunk("imhd", pack("<H", rid) + bytes(20))
                          + _chunk("IM01", _chunk("SMAP", b"unchanged")))
        neighbor = obj(3)
        info = _chunk("STAB", b"unchanged symbols")
        before = _chunk("room", b"\x06" + info + obj(7) + neighbor)
        after = graft_room_image(before, 7, 2, 1, b"\xff\x05")
        root, = parse_chunks(after)
        body = _payload(after, root)[1:]
        names, target, sibling = parse_chunks(body)
        self.assertEqual(body[names.offset:names.end], info)
        self.assertEqual(body[sibling.offset:sibling.end], neighbor)
        _, art = parse_chunks(_payload(body, target))
        smap, overlay = art.children
        self.assertEqual(smap.tag, "SMAP")
        self.assertEqual(overlay.tag, "BOMP")
        self.assertEqual(art.size, 8 + smap.size + overlay.size)
        with self.assertRaisesRegex(ValueError, "matching"):
            graft_room_image(before, 10, 2, 1, b"\xff\x05")
        with self.assertRaisesRegex(ValueError, "unmodified"):
            graft_room_image(after, 7, 2, 1, b"\xff\x05")
