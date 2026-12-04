"""Offsets are relative to the OFFS payload and lead to exact RGB bytes."""

import unittest
from struct import pack, unpack_from

from adventure_studio.scumm_room_palette_sets import RoomPaletteSet, append_room_palette_sets


def chunk(tag, data):
    return tag + pack(">I", 8 + len(data)) + data


def original_pals(base):
    return chunk(b"PALS", chunk(b"WRAP", chunk(b"OFFS", pack("<I", 12)) + chunk(b"APAL", base)))


class RoomPaletteSetsTest(unittest.TestCase):
    def setUp(self):
        self.base = bytes(range(256)) * 3
        self.original = original_pals(self.base)

    def test_no_variants_does_not_change_compiler_output(self):
        self.assertIs(append_room_palette_sets(self.original, ()), self.original)

    def test_two_named_alternates_keep_untouched_slots_and_base_bytes(self):
        dusk = RoomPaletteSet("Abend", ((6, (123, 10, 23)), (255, (11, 12, 13))))
        dawn = RoomPaletteSet("Morgen", ((6, (88, 132, 35)),))
        result = append_room_palette_sets(self.original, (dusk, dawn))
        self.assertEqual(len(result), len(self.original) + 2 * (776 + 4))
        self.assertEqual(unpack_from(">I", result, 4)[0], len(result))
        self.assertEqual(unpack_from(">I", result, 12)[0], len(result) - 8)
        self.assertEqual(unpack_from(">I", result, 20)[0], 20)
        payloads = [24 + value for value in unpack_from("<3I", result, 24)]
        self.assertEqual(payloads, [44, 820, 1596])
        palettes = [result[start:start+768] for start in payloads]
        self.assertEqual(palettes[0], self.base)
        self.assertEqual(palettes[1][18:21], bytes((123, 10, 23)))
        self.assertEqual(palettes[1][-3:], bytes((11, 12, 13)))
        self.assertEqual(palettes[2][18:21], bytes((88, 132, 35)))
        self.assertEqual(palettes[2][-3:], self.base[-3:])
        self.assertEqual(palettes[1][21:765], self.base[21:765])

    def test_invalid_chunks_and_duplicate_names_or_indices_fail_closed(self):
        valid = RoomPaletteSet("Abend", ((1, (0, 0, 0)),))
        with self.assertRaisesRegex(ValueError, "PALS"):
            append_room_palette_sets(self.original[:-3], (valid,))
        with self.assertRaisesRegex(ValueError, "Name"):
            append_room_palette_sets(self.original, (valid, valid))
        for bad in (
            ((1, (1, 2, 3)), (1, (4, 5, 6))),
            ((1, (1, 2, 256)),),
            ((256, (1, 2, 3)),),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RoomPaletteSet("Abend", bad)
