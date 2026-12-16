import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scrolling_fixture
from adventure_studio.scumm_cursor import CursorAppearance, import_cursor_png, install_cursor_appearance, preview_cursor
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE


class CursorAppearanceTest(unittest.TestCase):
    def test_native_json_and_combined_story_round_trip(self):
        story = EXAMPLE.read_text()
        default = compose_story_project(story)
        cursor = CursorAppearance(2, 3, bytes((1, 7, 7, 2, 7, 7)), 1, 2, 7)
        modified = replace(parse_document(default), cursor_appearance=cursor)
        self.assertNotIn("cursor_appearance", json.loads(default))
        raw = canonical_json(modified)
        self.assertEqual(parse_document(raw).cursor_appearance, cursor)
        saved = canonical_studio_project(story, raw)
        story2, native = parse_studio_project(saved)
        self.assertEqual(parse_document(native).cursor_appearance, cursor)
        self.assertEqual(canonical_studio_project(story2, native), saved)
        self.assertEqual(canonical_json(replace(parse_document(native), cursor_appearance=None)), default)

    def test_png_padding_preview_and_fail_closed_geometry(self):
        from PIL import Image

        palette = scrolling_fixture().palette
        with TemporaryDirectory() as work:
            p = Path(work) / "pointer.png"
            rgba = Image.new("RGBA", (11, 6), (0, 0, 0, 0))
            rgba.putpixel((6, 2), (*palette[1], 255))
            rgba.putpixel((7, 2), (*palette[2], 127))
            rgba.save(p)
            cursor = import_cursor_png(p, palette, 6, 2)
        w, h, pixels = cursor.padded()
        self.assertEqual((w, h, len(pixels)), (16, 8, 128))
        self.assertNotEqual(pixels[38], cursor.transparent)
        self.assertEqual(pixels[39], cursor.transparent)
        self.assertEqual(pixels[127], cursor.transparent)
        self.assertTrue(preview_cursor(cursor, palette, mark=False).getchannel("A").getbbox())
        with self.assertRaisesRegex(ValueError, "innerhalb"):
            replace(cursor, x=11)
        with self.assertRaisesRegex(ValueError, "Speicher|speicher"):
            CursorAppearance(129, 128, b"", 0, 0, 0)
        with self.assertRaisesRegex(ValueError, "sichtbare"):
            CursorAppearance(2, 2, bytes(4), 0, 0, 0)

    def test_reuses_only_native_pointer_object_and_order(self):
        source = ("""    object cursor {
        x = 0;
        y = 0;
        w = 16;
        h = 16;
        name = "cursor";
    }
    script showCursor() {
        if(cursorOn) return;
    }
""")
        pointer = CursorAppearance(3, 5, bytes([17] * 14 + [24]), 2, 4, 17)
        generated = install_cursor_appearance(source, pointer)
        self.assertIn('w = 8;\n        h = 8;\n        name = "Studio Pointer";', generated)
        commands = ["loadFlObject(cursor,ResRoom)", "setCursorImage(cursor,ResRoom)",
                    "setCursorHotspot(2,4)", "setCursorTransparency(17)"]
        offsets = [generated.index(command) for command in commands]
        self.assertEqual(offsets, sorted(offsets))
        with self.assertRaisesRegex(ValueError, "Zeigerressource"):
            install_cursor_appearance(source.replace("object cursor", "object something"), pointer)
