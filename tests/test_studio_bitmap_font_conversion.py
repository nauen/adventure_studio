"""Contract for exact BMP slot-offset conversion using the existing native tool."""

from hashlib import sha256
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_bitmap_font_conversion import prepare_bitmap_font
from test_studio_bitmap_charset import bordered_sheet


def small_char(base=128, first=b"\x54"):
    n = base + 2
    table = [0] * base + [4 + 4*n, 4 + 4*n + 5]
    font = pack("<BBH", 2, 2, n) + b"".join(pack("<I", value) for value in table)
    font += bytes((2, 2, 0, 0)) + first + bytes((1, 2, 0, 0, 0x50))
    body = bytes(15) + font
    payload = pack("<IH", len(body)-9, 0x0363) + body
    return pack(">4sI", b"CHAR", 8+len(payload)) + payload


class BitmapFontConversionTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.native = small_char()

    def runner(self, args, **flags):
        self.calls.append(args)
        self.assertTrue(flags["check"])
        self.assertTrue(Path(args[args.index("-ibmp") + 1]).read_bytes().startswith(b"BM"))
        Path(args[args.index("-ochar")+1]).write_bytes(self.native)

    def test_selected_bitmap_yields_a_canonical_sparse_charset_without_requiring_full_ascii(self):
        with TemporaryDirectory() as work:
            char = Path(work)/"char"
            char.touch()
            source = bordered_sheet()
            selected = prepare_bitmap_font(source, 128, char, runner=self.runner)
            self.assertEqual(selected.source_sha256, sha256(source).hexdigest())
            self.assertEqual(selected.char_bytes, self.native)
            self.assertEqual([x.slot for x in selected.plan.glyphs], [128,129])
            self.assertEqual(self.calls[0][self.calls[0].index("-ibmp-base")+1], "128")

    def test_changed_slot_or_pixels_are_rejected_after_conversion(self):
        with TemporaryDirectory() as work:
            char = Path(work)/"char"
            char.touch()
            for data, error in ((small_char(124), "Slots"),(small_char(first=b"\x04"), "Pixel")):
                self.native = data
                with self.subTest(error=error), self.assertRaisesRegex(ValueError,error):
                    prepare_bitmap_font(bordered_sheet(), 128, char, runner=self.runner)
