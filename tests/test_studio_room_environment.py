"""One reviewed transfer for the room backdrop, occlusion and walk graph."""
from dataclasses import replace
from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_assets import ZPlane
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_indexed_palette import swap_palette_slots
from adventure_studio.studio_sequences import author_room_walkbox
from adventure_studio.studio_walkbox_exchange import export_room_walkbox_exchange
from adventure_studio.studio_room_environment import apply_environment, preview_environment
from test_studio_indexed_room_background import demo, image


def png(bitmap):
    f = BytesIO()
    bitmap.save(f, "PNG")
    return f.getvalue()


def package(artwork, mask, walk=None, mask_name="ZP01.png"):
    out = BytesIO()
    with ZipFile(out, "w") as archive:
        with Image.open(BytesIO(artwork.bmp())) as indexed:
            archive.writestr("hintergrund.png", png(indexed))
        archive.writestr(mask_name, png(mask))
        if walk is not None:
            archive.writestr("laufbereiche.box", walk)
    return out.getvalue()


class RoomEnvironmentTest(TestCase):
    def fixture(self):
        target = demo()
        room = target.rooms[0]
        self.assertFalse(room.walkboxes)
        with_boxes = author_room_walkbox(canonical_json(target), room.name, 1,
                                        "12,75;307,75;307,144;12,144")
        return target, room, swap_palette_slots(image(room), 9, 10), with_boxes

    def test_graphics_occlusion_and_walkable_area_apply_together_only_after_review(self):
        target, room, art, with_boxes = self.fixture()
        w, h = art.width, art.height
        plane = Image.new("L", (w, h))
        plane.putpixel((6, 12), 255)
        payload = package(art, plane, export_room_walkbox_exchange(with_boxes, room.name))
        raw = canonical_json(target)
        preview = preview_environment(raw, room.name, payload)
        self.assertEqual(preview.mask_count, 1)
        self.assertEqual(preview.walkbox_count, 1)
        after = parse_document(apply_environment(raw, room.name, payload, preview.ticket))
        source_box = parse_document(with_boxes).rooms[0].walkboxes[0]
        imported = after.rooms[0]
        self.assertEqual(imported.walkboxes[0].corners, source_box.corners)
        self.assertEqual(imported.pixels, art.indices)
        self.assertEqual(imported.palette, art.palette)
        expected = bytearray(w * h)
        expected[12 * w + 6] = 1
        self.assertEqual(imported.zplanes, (ZPlane(1, bytes(expected)),))
        self.assertEqual(imported.hotspots, room.hotspots)
        self.assertEqual(after.interaction_sequences, target.interaction_sequences)
        self.assertEqual(after.rooms[1:], target.rooms[1:])
        newer = canonical_json(replace(target, id="NewProject"))
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_environment(newer, room.name, payload, preview.ticket)

    def test_graphics_only_preserves_walkboxes_and_invalid_plane_rejects_entire_package(self):
        _, room, art, with_boxes = self.fixture()
        plane = Image.new("L", (art.width, art.height))
        bad = package(art, plane, mask_name="ZP02.png")
        with self.assertRaisesRegex(ValueError, "lückenlose"):
            preview_environment(with_boxes, room.name, bad)
        payload = package(art, plane)
        preview = preview_environment(with_boxes, room.name, payload)
        self.assertIsNone(preview.walkbox_count)
        imported = parse_document(preview.project).rooms[0]
        self.assertEqual(imported.walkboxes, parse_document(with_boxes).rooms[0].walkboxes)
