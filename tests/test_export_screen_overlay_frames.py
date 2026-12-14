"""A native screen overlay is separate from the ordinary room-object image."""
import os
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_export_inspection import ExportResource, inspect_export
from adventure_studio.scumm_project import parse_document
from adventure_studio import scumm_room_bitmap
from test_export_object_frames import sample_rows
from test_scumm_export_inspection import chunk


def sample_with_two_encodings(payload):
    obj, colors, rows = sample_rows()
    root, = scumm_room_bitmap.parse_chunks(obj.data)
    state = next(child for child in root.children if child.tag == "IM01")
    variant = chunk("IM01", obj.data[state.offset+8:state.end] + chunk("BOMP", payload))
    data = chunk("OBIM", obj.data[8:state.offset] + variant + obj.data[state.end:])
    return obj, colors, (rows[0], ExportResource(obj.room, "OBIM", obj.number, True, data, "Service"))


class ExportScreenOverlayFrames(TestCase):
    def test_selects_actual_overlay_without_replacing_room_representation(self):
        # 3x2 overlay on an 8x1 ordinary room representation. A repeated
        # transparent pair followed by a literal; then three literal values.
        payload = bytes.fromhex("00000300020000000000 0400 03ff 002a 0400 0400ff07")
        obj, colors, rows = sample_with_two_encodings(payload)
        self.assertEqual(scumm_room_bitmap.object_frame_states(rows, obj.key), (1, 2))
        self.assertEqual(scumm_room_bitmap.object_screen_frame_states(rows, obj.key), (1,))
        fallback = scumm_room_bitmap.object_frame_image(rows, obj.key, 1)
        self.assertEqual((fallback.size, fallback.info.get("transparency")), ((8, 1), None))
        image = scumm_room_bitmap.object_frame_image(rows, obj.key, 1, screen_overlay=True)
        self.assertEqual((image.mode, image.size), ("P", (3, 2)))
        self.assertEqual(image.tobytes(), bytes([255, 255, 42, 0, 255, 7]))
        self.assertEqual(image.getpalette(), list(colors))
        self.assertEqual(list(image.convert("RGBA").getchannel("A").getdata()), [0, 0, 255, 255, 0, 255])
        from adventure_studio.studio_export_inspection_controls import download_object_frame, object_image_choices
        self.assertEqual(object_image_choices(rows, obj.key), [
            ("Zustand 1 · Raumgrafik", "room:1"), ("Zustand 2", "room:2"),
            ("Zustand 1 · Transparente Einblendung", "screen:1"),
        ])
        with Image.open(download_object_frame(rows, obj.key, "screen:1")) as png:
            self.assertEqual((png.mode, png.size, png.info["transparency"]), ("P", (3, 2), 255))
            self.assertEqual(png.tobytes(), image.tobytes())
        with self.assertRaisesRegex(ValueError, "verfügbaren"):
            download_object_frame(rows, obj.key, "screen:2")
        with self.assertRaisesRegex(ValueError, "BOMP"):
            scumm_room_bitmap.object_frame_image(rows, obj.key, 2, screen_overlay=True)

    def test_final_run_is_clipped_and_short_packet_does_not_read_the_next_row(self):
        header = "00000300020000000000"
        clipped = bytes.fromhex(header + " 0200 0b2a 0400 0400ff07")
        obj, _, rows = sample_with_two_encodings(clipped)
        image = scumm_room_bitmap.object_frame_image(rows, obj.key, 1, screen_overlay=True)
        self.assertEqual(image.tobytes(), bytes([42, 42, 42, 0, 255, 7]))
        corrupt = bytes.fromhex(header + " 0200 042a 0400 0400ff07")
        obj, _, rows = sample_with_two_encodings(corrupt)
        with self.assertRaisesRegex(ValueError, "BOMP"):
            scumm_room_bitmap.object_frame_image(rows, obj.key, 1, screen_overlay=True)

    def test_exact_previously_played_lighthouse_overlay_preserves_transparency(self):
        path = os.environ.get("LH_OVERLAY_EXPORT")
        if not path:
            self.skipTest("exact original Lighthouse export not supplied")
        self.assertEqual(sha256(Path(path).read_bytes()).hexdigest(),
                         "d05f53066485ee820929d35fef0145a6ca64a1387733e97fe8d15686c03c3b32")
        rows = inspect_export(path)
        key = "room-5/room/OBIM-5"
        self.assertEqual(scumm_room_bitmap.object_screen_frame_states(rows, key), (1,))
        with ZipFile(path) as archive:
            document = parse_document(archive.read("project.json").decode())
        overlay, = (step for seq in document.interaction_sequences if seq.room == "Harbor"
                    for step in seq.steps if type(step).__name__ == "ScreenOverlayStep")
        bitmap = scumm_room_bitmap.object_frame_image(rows, key, 1, screen_overlay=True)
        self.assertEqual(bitmap.size, (overlay.width, overlay.height))
        self.assertEqual(bitmap.convert("RGBA").getchannel("A").tobytes(), overlay.rgba[3::4])
        self.assertEqual(bitmap.tobytes().count(255), overlay.rgba[3::4].count(0))
        encoded = BytesIO()
        bitmap.save(encoded, format="PNG")
        encoded.seek(0)
        with Image.open(encoded) as stored:
            self.assertEqual((stored.mode, stored.info["transparency"]), ("P", 255))
            self.assertEqual(stored.tobytes(), bitmap.tobytes())
            self.assertEqual(stored.getpalette(), bitmap.getpalette())
