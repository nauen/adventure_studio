"""Inventory paging recognition must discriminate native object art from Ego."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from adventure_studio.scumm_inventory_paging_probe import inventory_page_matches, paging_world_item_center


class InventoryPagingProbeTests(unittest.TestCase):
    def test_compact_paging_detects_stale_icons_and_requires_partial_last_page(self):
        self.assertTrue(inventory_page_matches([0, 0, 0, 0, 60, 60, 60, 60, 0], 4, 4))
        self.assertTrue(inventory_page_matches([0, 0, 0, 0, 0, 0, 0, 0, 60], 8, 4))
        self.assertFalse(inventory_page_matches([60, 0, 0, 0, 0, 0, 0, 0, 60], 8, 4))
        self.assertFalse(inventory_page_matches([0, 0, 0, 0, 0, 0, 0, 0, 0], 8, 4))

    def test_find_native_item_in_presence_of_same_colored_ego_pixels(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frame.png"
            image = Image.new("RGB", (1024, 768), (246, 173, 90))
            draw = ImageDraw.Draw(image)
            # Same yellow as the item, but not the 32x32 world sprite.
            draw.rectangle((490, 346, 510, 355), fill=(246, 246, 65))
            draw.rectangle((500, 377, 513, 400), fill=(246, 246, 65))
            draw.rectangle((544, 384, 575, 415), fill=(246, 246, 65))
            draw.rectangle((546, 386, 573, 413), fill=(90, 60, 32))
            image.save(path)
            self.assertEqual(paging_world_item_center(path, (245, 245, 65)), (560, 400))
            # The actor remains after pickup; it must not be a world object.
            draw.rectangle((544, 384, 575, 415), fill=(246, 173, 90))
            image.save(path)
            self.assertIsNone(paging_world_item_center(path, (245, 245, 65)))

    def test_identical_separated_item_markers_are_ambiguous(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frame.png"
            image = Image.new("RGB", (1024, 768), (246, 173, 90))
            draw = ImageDraw.Draw(image)
            for x in (320, 544):
                draw.rectangle((x, 384, x + 31, 415), fill=(246, 246, 65))
                draw.rectangle((x + 2, 386, x + 29, 413), fill=(90, 60, 32))
            image.save(path)
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                paging_world_item_center(path, (245, 245, 65))
