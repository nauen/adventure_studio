"""Camera probes must distinguish every actually representable Harbor strip."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_lighthouse import EXAMPLE, author_project
from lighthouse_camera_cut_oracle import HarborViewport


class HarborViewportTests(unittest.TestCase):
    def test_art_distinguishes_every_strip_including_uniform_sky_at_right_edge(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        harbor = next(r for r in parse_document(raw).rooms if r.name == "Harbor")
        classifier = HarborViewport(harbor)
        image = Image.frombytes("P", (640, 200), harbor.pixels)
        image.putpalette([c for rgb in harbor.palette for c in rgb])
        for offset in range(0, 321, 8):
            with self.subTest(offset=offset):
                frame = Image.new("RGB", (1024, 768))
                art = image.crop((offset, 0, offset + 320, 200)).convert("RGB")
                frame.paste(art.resize((640, 400), Image.Resampling.NEAREST), (192, 184))
                ImageDraw.Draw(frame).rectangle((490, 355, 542, 435), fill=(195, 40, 45))
                self.assertEqual(classifier.read(frame), offset + 160)
        self.assertIsNone(classifier.read(Image.new("RGB", (1024, 768))))
