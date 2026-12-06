"""A pinned ScummC-generated Station 7 costume retains its native indexed pixels."""
from base64 import b64decode
from hashlib import sha256
import unittest


# Standalone COST from StationTechnicianCostume in the regular Station 7 export
# 47684689848, artifact 16002329283, tentacle.001 decoded with XOR 0x69.
COST = b64decode(
    "Q09TVAAAAsC4AgAAQ09j2RAREhMUFRYXGBkaGxwdHh8gISIjJCUmJygpKissLS4vIgIAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAA6AgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMgE3ATwBQQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AABeAWMBaAFtAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIoBjwGUAZkBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAtgG7AcAB"
    "xQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADiAecB7AHxAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA4CEwIYAh0CAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAAAAAAEAAQAAAQACAAABAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEA"
    "BAAAAQAFAAABAAYAAAEABwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAIAAABAAkAAAEACgAAAQALAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAABAAwAAAEADQAAAQAOAAABAA8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAEAAAAQARAAABABIA"
    "AAEAEwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAUAIABABUAgAEAFgCAAQAXAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAA8AhgAIAD0/+H/AAAAAABKaBAAEGgQABBoEFYCW2VoEFYCW2VoEFYCW2VoEFYCW2VoEFYCW2VoEFYCW2VoEAAIW2VoEAAI"
    "W2VoEAAIW2VoEAAIW2VoEFYCW2VoEFYCW2VoEFYCW2VoEFYCW2VoEFYACmgQVgAKaBAAEGgQAEY="
)
NATIVE_PIXELS = "d18880574789b56d1e9d00fb9dd796e2d10929836937fa39388489fe7adecc5d"

# Original indexed room palette from the same linked export.
PALS = b64decode(
    "UEFMUwAAAyRXUkFQAAADHE9GRlMAAAAMDAAAAEFQQUwAAAMIRoK+Xzwj8K9f/9xLPNxaMtzceEa04VC0oOY3JzE+QVh4KDdG"
    "bKa5YGZxNDtCQ0lPAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKC06RDcvwbif5ngtPEZfVcPctG7w+rktAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAA"
)

class ScummCostumeViewTest(unittest.TestCase):
    def test_reads_real_classic_picture_without_palette_renumbering(self):
        from adventure_studio.scumm_costume_view import costume_pictures, read_costume_picture

        pictures = costume_pictures(COST)
        self.assertEqual(pictures, ((0, 0),))
        f = read_costume_picture(COST, *pictures[0])
        self.assertEqual((f.width, f.height, f.x, f.y), (24, 32, -12, -31))
        self.assertEqual(bytes(f.palette_slots), bytes(range(16, 48)))
        self.assertEqual(sha256(f.pixels).hexdigest(), NATIVE_PIXELS)

    def test_native_pals_and_matching_bmp_reproduce_source_rgba(self):
        from adventure_studio.scumm_assets import _indexed_bmp
        from adventure_studio.scumm_costume_view import read_costume_picture, read_costume_palette

        fmt = read_costume_picture(COST, 0, 0)
        palette = read_costume_palette(PALS)
        bmp = _indexed_bmp(1, 1, bytes([26]), palette)
        self.assertEqual(read_costume_palette(bmp), palette)
        rgba = fmt.preview(palette)
        self.assertEqual(rgba.mode, "RGBA")
        # RGBA oracle is from the independently saved project before native
        # palette remapping: local index 0 is transparent, other slots RGB.
        self.assertEqual(sha256(rgba.tobytes()).hexdigest(),
                         "ada9e60ecaac6a24e7d12562ae8baa5212231251f70d8b7fdb453b89dff53179")
        with self.assertRaises(ValueError):
            fmt.preview(palette[:16])

    def test_viewer_rejects_unaddressable_picture_indices_in_a_limb(self):
        from adventure_studio.scumm_costume_view import costume_pictures

        original = COST[8:]
        table, bitmap = 570, 572
        larger = original[:table] + (table + 257 * 2).to_bytes(2, "little") * 257 + original[bitmap:]
        larger = len(larger).to_bytes(4, "little") + larger[4:]
        malformed = b"COST" + (8 + len(larger)).to_bytes(4, "big") + larger
        with self.assertRaisesRegex(ValueError, "Bildnummer"):
            costume_pictures(malformed)

    def test_rejects_bad_envelope_offsets_and_truncated_run(self):
        from adventure_studio.scumm_costume_view import costume_pictures, read_costume_picture

        for bad in (b"AKOS"+COST[4:], COST[:-1]):
            with self.subTest(bad=bad[:8]), self.assertRaises(ValueError):
                costume_pictures(bad)
        bad = bytearray(COST)
        bad[8+42:8+44] = b"\x01\x00"  # limb table points into the header
        with self.assertRaises(ValueError):
            costume_pictures(bytes(bad))
        malformed = bytearray(COST[:-1])
        malformed[4:8] = len(malformed).to_bytes(4, "big")
        malformed[8:12] = (len(malformed)-8).to_bytes(4, "little")
        with self.assertRaises(ValueError):
            read_costume_picture(bytes(malformed), 0, 0)
