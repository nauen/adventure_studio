from dataclasses import replace
from io import BytesIO
from struct import pack
import unittest

from PIL import Image

from adventure_studio.scumm_assets import ZPlane
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_zplane_exchange import review_zplane_exchange, apply_zplane_exchange
from test_palette_demo import PaletteDemoTests


def one_pixel_mask(width, height, white=0x80):
    # First strip fills its first row and then zeroes the rest. Others are empty.
    columns = width // 8
    first = 8 + columns * 2
    tail = bytes((0x81, white)) + bytes((0x80, 0)) * ((height - 1 + 255) // 256)
    body = pack("<H", first) + bytes((columns - 1) * 2) + tail
    return b"ZP01" + pack(">I", 8+len(body)) + body


class ZPlaneExchangeTest(unittest.TestCase):
    def setUp(self):
        self.game = PaletteDemoTests.game()
        room = self.game.rooms[0]
        self.room = room.name
        self.size = (room.geometry.room_width, room.geometry.room_height)
        self.raw = canonical_json(self.game)
        self.native = one_pixel_mask(*self.size)

    def test_preview_and_download_then_explicitly_adopt_the_selected_plane(self):
        review = review_zplane_exchange(self.raw, self.room, 1, self.native, None, None, True)
        self.assertIn("Noch nicht übernommen", review.summary)
        self.assertEqual(self.raw, canonical_json(self.game))
        for download in (review.mask.bmp(), review.mask.png()):
            with Image.open(BytesIO(download)) as pixels:
                self.assertEqual(pixels.size, self.size)
                self.assertEqual(pixels.convert("L").getpixel((0,0)), 255)
                self.assertEqual(pixels.convert("L").getpixel((1,0)), 0)
        after = parse_document(apply_zplane_exchange(self.raw, self.room, 1, self.native,
                                                     None, None, True, review.ticket))
        self.assertEqual(after.rooms[0].zplanes, (ZPlane(1, review.mask.pixels),))
        self.assertEqual(replace(after.rooms[0], zplanes=()), self.game.rooms[0])
        self.assertEqual(after.rooms[1:], self.game.rooms[1:])

    def test_rejects_stale_file_or_mask_but_keeps_download_possible(self):
        result = review_zplane_exchange(self.raw, self.room, 1, self.native, None, None, True)
        changed = one_pixel_mask(*self.size, white=0x01)
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_zplane_exchange(self.raw, self.room, 1, changed, None, None, True, result.ticket)
        room = replace(self.game.rooms[0], zplanes=(ZPlane(1, bytes(self.size[0]*self.size[1])),))
        raw_other = canonical_json(replace(self.game, rooms=(room,*self.game.rooms[1:])))
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_zplane_exchange(raw_other, self.room, 1, self.native, None, None, True, result.ticket)
        standalone = review_zplane_exchange(None, None, None, self.native, *self.size, False)
        self.assertIsNone(standalone.ticket)
        self.assertEqual(standalone.mask, result.mask)
