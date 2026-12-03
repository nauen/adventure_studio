"""The linked resource check rejects mutations and cannot pick a different room."""
from struct import pack
import unittest

from adventure_studio.scumm_lighthouse_walkbox_exchange_probe import verify_linked_room

from test_scumm_boxedit_io import block, ROUTES, SCALES, ZERO, LEFT, RIGHT, NAMED


def linked_room(boxes, routes, scale):
    return block(b"ROOM", block(b"BOXD", pack("<H", len(boxes) + 1) + ZERO + b"".join(boxes))
                 + block(b"BOXM", routes) + block(b"SCAL", scale))


def encoded(*rooms):
    return bytes(x ^ 0x69 for x in block(b"LECF", b"".join(block(b"LFLF", r) for r in rooms)))


class LinkedWalkboxExchangeTests(unittest.TestCase):
    def setUp(self):
        self.resource = NAMED + block(b"BOXM", b"\xff" + ROUTES) + block(b"SCAL", SCALES)
        self.room = linked_room((LEFT, RIGHT), b"\xff" + ROUTES, SCALES)

    def test_exact_downloaded_resources_are_present_in_one_linked_room(self):
        data = encoded(linked_room((LEFT,), bytes((0, 0, 0, 255, 1, 1, 1, 255)), bytes(32)), self.room)
        report = verify_linked_room(data, self.resource)
        self.assertEqual(report["first_box"][0], [-8, 70])
        self.assertEqual(report["scale_word"], 0x8002)
        self.assertEqual(report["scale_bytes"], SCALES.hex())

    def test_changed_geometry_routes_scale_or_ambiguous_room_fails(self):
        for game, expected in (
            (encoded(linked_room((RIGHT, LEFT), b"\xff" + ROUTES, SCALES)), "one linked room"),
            (encoded(linked_room((LEFT, RIGHT), ROUTES, SCALES)), "Linked BOXM"),
            (encoded(linked_room((LEFT, RIGHT), b"\xff" + ROUTES, bytes(32))), "Linked SCAL"),
            (encoded(self.room, self.room), "one linked room"),
        ):
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, expected):
                verify_linked_room(game, self.resource)
