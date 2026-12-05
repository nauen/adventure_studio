"""Short checks for a native handoff probe that must reject stale or duplicate icons."""
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_launch import INVENTORY_REGION
from lighthouse_inventory_handoff_oracle import STAGES, observe_inventory_handoffs


WIRE = (245, 220, 40)
KEY = (30, 240, 115)
NOTE = (185, 90, 225)


def frames(directory, invalid=None):
    left, top, _, _ = INVENTORY_REGION
    for stage, held in STAGES:
        image = Image.new("RGB", (1024, 768))
        draw = ImageDraw.Draw(image)
        icons = [(2, KEY), (3, NOTE)]
        if held or (invalid == "stale" and stage == "after-native-load"):
            icons.append((1, WIRE))
        if invalid == "duplicate" and stage == "after-repeat-return":
            icons.append((4, WIRE))
        if invalid == "control" and stage == "after-give":
            icons = [icon for icon in icons if icon[1] != NOTE]
        for slot, marker in icons:
            x, y = left + slot % 4 * 80 + 4, top + slot // 4 * 40 + 4
            draw.rectangle((x, y, x + 11, y + 11), fill=marker)
        image.save(directory / f"scummvm-handoff-{stage}.png")


class HandoffOracleTest(unittest.TestCase):
    def test_reads_real_slot_pixels_and_keeps_unrelated_inventory(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            frames(folder)
            out = observe_inventory_handoffs(folder, WIRE, (KEY, NOTE))
            self.assertEqual(list(out), [name for name, _ in STAGES])
            self.assertEqual(sum(out["after-return"]["wire_slots"]), 144)

    def test_rejects_stale_load_duplicate_return_and_missing_control(self):
        for fault, stage in (("stale", "after-native-load"), ("duplicate", "after-repeat-return"),
                             ("control", "after-give")):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as work:
                folder = Path(work)
                frames(folder, fault)
                with self.assertRaisesRegex(AssertionError, stage):
                    observe_inventory_handoffs(folder, WIRE, (KEY, NOTE))
