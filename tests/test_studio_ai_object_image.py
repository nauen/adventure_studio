from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import unittest

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.story import AssetRef
from adventure_studio.story_ai import preview_ai_response
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_ai_object_image import prepare_review_object_image
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from test_v6_ai_review_and_play_contract import REQUEST, STORY, response


class AIObjectImageTests(unittest.TestCase):
    def setUp(self):
        self.raw = STORY.read_text()
        self.original_native = compose_story_project(self.raw)
        payload = {"request": REQUEST, "story": json.loads(self.raw)}
        self.candidate = parse_story_document(
            preview_ai_response(self.raw, response("", json.dumps(payload))).edit.story_json)
        room = parse_document(compose_story_project(canonical_story_json(self.candidate))).rooms[0]
        self.before = next(h for h in room.hotspots if h.id == "CopperKey")
        self.slot = next(i for i, rgb in enumerate(room.palette) if i not in self.before.sprite_pixels
                         and rgb != (0, 0, 0) and room.palette.index(rgb) == i)
        with BytesIO() as data:
            Image.new("RGB", (self.before.width, self.before.height), room.palette[self.slot]).save(data, format="PNG")
            self.png = data.getvalue()

    def candidate_with(self, content):
        asset = AssetRef("NewKeyImage", "item", "CopperKey", "object_sprite",
                         "user-selected-image", sha256(content).hexdigest())
        return canonical_story_json(replace(self.candidate, assets=(asset,)))

    def test_exact_picture_is_staged_on_the_expected_object_and_survives_reopen(self):
        preview = prepare_review_object_image(
            self.candidate_with(self.png), self.original_native, "NewKeyImage", self.png)
        self.assertEqual(preview.resource.target_id, "CopperKey")
        expected = bytes((self.slot,)) * (self.before.width * self.before.height)
        story, native = parse_studio_project(canonical_studio_project(preview.story, preview.native))
        room = next(r for r in parse_document(native).rooms if r.name == "Harbor")
        changed = next(item for item in room.hotspots if item.id == "CopperKey")
        self.assertEqual(changed.sprite_pixels, expected)
        self.assertTrue(changed.authored_sprite)
        self.assertEqual(parse_story_document(story).puzzles[0].requires, ("CopperKey",))
        self.assertNotIn("CopperKey", self.original_native)
        self.assertEqual(parse_story_document(self.raw).puzzles[0].requires, ("Key",))

    def test_file_identity_and_actual_image_format_both_matter(self):
        different = b"a different local file"
        with self.assertRaisesRegex(ValueError, "entspricht nicht"):
            prepare_review_object_image(self.candidate_with(self.png), self.original_native, "NewKeyImage", different)
        with self.assertRaisesRegex(ValueError, "PNG-Objektbild nicht lesbar"):
            prepare_review_object_image(self.candidate_with(different), self.original_native, "NewKeyImage", different)
        with self.assertRaisesRegex(ValueError, "Objektbild wählen"):
            prepare_review_object_image(self.candidate_with(self.png), self.original_native, "Other", self.png)

    def test_another_unresolved_resource_is_never_discarded(self):
        story = parse_story_document(self.candidate_with(self.png))
        other = AssetRef("HarborBackdrop", "scene", "Harbor", "background", "offline", "a" * 64)
        candidate = canonical_story_json(replace(story, assets=(*story.assets, other)))
        with self.assertRaisesRegex(ValueError, "versioned asset references"):
            prepare_review_object_image(candidate, self.original_native, "NewKeyImage", self.png)
        self.assertIn("HarborBackdrop", candidate)
