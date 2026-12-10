"""Fixture must prove exact indexed pixels, not just another valid palette color."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import parse_document
from adventure_studio.story_ai import propose_story_change
from adventure_studio.story_ai_local_image import LocalObjectImage
from adventure_studio.studio_ai_object_image import stage_ai_object_image
from adventure_studio.studio_ai_review import AISelectionReview
from adventure_studio.studio_sequences import compose_story_project
from phase4_reviewed_image_fixture import IMAGE_ID, KEY_COLORS, assert_native_picture, pixels, png, provider
from test_v6_ai_review_and_play_contract import REQUEST, STORY


class Phase4FixtureTest(TestCase):
    def test_selected_file_preserves_both_palette_indices(self):
        raw = STORY.read_text()
        original = compose_story_project(raw)
        data = png()
        review = AISelectionReview.from_proposal(propose_story_change(raw, REQUEST, provider,
                                                                     image=LocalObjectImage(data)))
        choice = stage_ai_object_image(raw, original, review, review.selected, IMAGE_ID, data)
        story, native = choice.accept(raw, original, review, review.selected)
        self.assertIn("CopperKey", story)
        harbor = next(r for r in parse_document(native).rooms if r.name == "Harbor")
        key = next(h for h in harbor.hotspots if h.id == "CopperKey")
        self.assertTrue(key.authored_sprite)
        self.assertEqual(key.sprite_pixels, pixels(key.width, key.height))

    def test_screenshot_oracle_rejects_flat_sprite_and_mismatched_marker(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            file = folder / "CopperKey-visible.png"
            screen = Image.new("RGB", (1024, 768))
            draw = ImageDraw.Draw(screen)
            draw.rectangle((410, 320, 441, 351), fill=KEY_COLORS[0])
            screen.save(file)
            with self.assertRaises(AssertionError):
                assert_native_picture(folder)
            draw.rectangle((418, 328, 433, 343), fill=KEY_COLORS[1])
            screen.save(file)
            assert_native_picture(folder)
