"""A selected costume can round-trip through the same pinned standalone compiler."""
from io import BytesIO
from pathlib import Path
import os
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_costume_view import costume_pictures, read_costume_picture, read_costume_palette
from adventure_studio.scumm_project import GameDocument, canonical_json
from adventure_studio.studio_costume_resource import costume_resource_zip
from adventure_studio.scumm_costume import CostumeAsset, CostumeAnimation, CostumeDirection, CostumeFrame


def project():
    palette = ((0, 0, 0),) * 17 + ((240, 150, 80),) + ((0, 0, 0),) * 30
    frame = CostumeFrame("Body", 8, 8, bytes([1]) * 64, -4, -4)
    costume = CostumeAsset("Pilot", palette, (frame,), (
        CostumeAnimation("walk", (CostumeDirection("S", ("Body",)),), index=8),
        CostumeAnimation("gesture", (CostumeDirection("S", ("Body",), False),), index=24),
    ))
    return costume, canonical_json(GameDocument("reuse", (scrolling_fixture(), destination_fixture()),
                                                costumes=(costume,)))


class CostumeResourceTest(unittest.TestCase):
    def test_refuses_unknown_costume_and_non_identifier_prefix_before_running_compiler(self):
        _, raw = project()
        for name, prefix in (("Unknown", None), ("Pilot", "-bad"), ("Pilot", "two words")):
            with self.subTest(name=name, prefix=prefix), self.assertRaises(ValueError):
                costume_resource_zip(raw, name, Path("/no-tool"), header_prefix=prefix)

    @unittest.skipUnless(os.environ.get("TEST_SCUMMC_ROOT"), "requires pinned native cost compiler")
    def test_exact_native_color_header_and_repeatable_download(self):
        costume, raw = project()
        upstream = Path(os.environ["TEST_SCUMMC_ROOT"])
        first = costume_resource_zip(raw, "Pilot", upstream, header_prefix="PILOT_")
        self.assertEqual(first, costume_resource_zip(raw, "Pilot", upstream, header_prefix="PILOT_"))
        with ZipFile(BytesIO(first)) as files:
            self.assertEqual(files.namelist(), ["Pilot-Palette.bmp", "Pilot.cost", "Pilot.h"])
            header = files.read("Pilot.h").decode()
            self.assertIn("#define PILOT_walk 8", header)
            self.assertIn("#define PILOT_gesture 24", header)
            palette = read_costume_palette(files.read("Pilot-Palette.bmp"))
            self.assertEqual(palette, costume.palette)
            data = files.read("Pilot.cost")
            image = read_costume_picture(data, *costume_pictures(data)[0]).preview(palette)
            self.assertEqual(image.size, (8, 8))
            self.assertEqual(image.getpixel((4, 4)), (*costume.palette[17], 255))
        with ZipFile(BytesIO(costume_resource_zip(raw, "Pilot", upstream))) as files:
            self.assertEqual(files.namelist(), ["Pilot-Palette.bmp", "Pilot.cost"])
