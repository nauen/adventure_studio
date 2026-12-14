"""A native object state should come back as editable indexed image data."""
import struct
from unittest import TestCase

from adventure_studio import scumm_room_bitmap
from adventure_studio.scumm_export_inspection import ExportResource
from test_scumm_export_inspection import chunk
from test_scumm_room_bitmap import smap, strip


def sample_rows():
    colors = bytes([11, 22, 33] * 256)
    other_colors = bytes([44, 55, 66] * 256)
    palette = chunk("PALS", chunk("WRAP", chunk("OFFS", struct.pack("<II", 16, 16 + 776))
                                     + chunk("APAL", colors) + chunk("APAL", other_colors)))
    meta = chunk("IMHD", struct.pack("<9H", 26, 2, 0, 0, 40, 45, 8, 1, 0))
    first = chunk("IM01", smap(strip(24, 5, (3, 3), (0, 6))))
    second = chunk("IM02", smap(strip(24, 0, (0, 7))))
    obj = ExportResource(2, "OBIM", 5, True, chunk("OBIM", meta + first + second), "Service")
    return obj, colors, (ExportResource(2, "PALS", 0, True, palette), obj)


class ExportObjectFramesTest(TestCase):
    def test_selects_an_exact_native_state_with_its_own_geometry_and_room_palette(self):
        obj, colors, rows = sample_rows()
        first = scumm_room_bitmap.object_frame_image(rows, obj.key, 1)
        second = scumm_room_bitmap.object_frame_image(rows, obj.key, 2)
        self.assertEqual((first.mode, first.size), ("P", (8, 1)))
        self.assertEqual(first.tobytes(), bytes([5] + [4] * 7))
        self.assertEqual(first.getpalette(), list(colors))
        self.assertEqual(second.tobytes(), bytes(8))
        self.assertEqual(second.getpalette(), list(colors))
        self.assertNotIn("transparency", second.info)

    def test_never_uses_another_room_or_substitutes_a_missing_state(self):
        obj, _, rows = sample_rows()
        with self.assertRaises(ValueError):
            scumm_room_bitmap.object_frame_image(rows, obj.key, 3)
        with self.assertRaises(ValueError):
            scumm_room_bitmap.object_frame_image(rows, obj.key.replace("room-2/", "room-4/"), 1)

    def test_existing_station_export_frames_equal_the_persisted_original_indices(self):
        import os
        from zipfile import ZipFile
        from adventure_studio.scumm_export_inspection import inspect_export
        from adventure_studio.scumm_project import parse_document

        archive = os.environ.get("STATION_OBJECT_EXPORT")
        if not archive:
            self.skipTest("exact original Station export not supplied")
        rows = inspect_export(archive)
        with ZipFile(archive) as source:
            document = parse_document(source.read("project.json").decode())
        for room_name, hotspot_id, key in (
            ("Reactor", "DoorLocalRepairPower", "room-1/room/OBIM-9"),
            ("Airlock", "WindowPanel", "room-5/room/OBIM-5"),
        ):
            room = next(room for room in document.rooms if room.name == room_name)
            hotspot = next(h for h in room.hotspots if h.id == hotspot_id)
            palette = [v for color in room.palette for v in color]
            self.assertEqual(scumm_room_bitmap.object_frame_states(rows, key), (1, 2))
            for state, expected in ((1, hotspot.sprite_pixels), (2, hotspot.open_sprite_pixels)):
                with self.subTest(room=room_name, state=state):
                    frame = scumm_room_bitmap.object_frame_image(rows, key, state)
                    self.assertEqual(frame.tobytes(), expected)
                    self.assertEqual(frame.getpalette()[:len(palette)], palette)
