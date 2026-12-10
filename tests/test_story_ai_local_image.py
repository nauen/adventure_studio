from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
import unittest

from PIL import Image

from adventure_studio.story_ai import proposal_messages, propose_story_change
from adventure_studio.story_ai_local_image import LocalObjectImage
from test_v6_ai_review_and_play_contract import STORY, REQUEST, response


class StoryAIImageBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.raw = STORY.read_text()
        with BytesIO() as data:
            Image.new("RGB", (16, 16), (90, 60, 10)).save(data, format="PNG")
            self.png = data.getvalue()
        self.image = LocalObjectImage(self.png)

    def test_only_resource_metadata_reaches_the_provider(self):
        def generate(system, user):
            self.assertNotIn(b64encode(self.png).decode(), user)
            meta = json.loads(user)["local_object_image"]
            self.assertEqual(meta, {"source_id": "picked-object-image", "digest": sha256(self.png).hexdigest(),
                                    "target_kind": "item", "asset_kind": "object_sprite", "width": 16, "height": 16})
            self.assertIn("Bilddatei bleibt im Studio", system)
            plan = json.loads(response(system, user))
            plan["operations"].append({"op": "put", "kind": "asset", "entity": {
                "id": "Image", "target_id": "CopperKey",
                **{key: meta[key] for key in ("source_id", "digest", "target_kind", "asset_kind")}}})
            return json.dumps(plan)
        candidate = propose_story_change(self.raw, REQUEST, generate, image=self.image)
        self.assertIn("ASSET_REFERENCE_UNSUPPORTED", candidate.edit.report.export_warning)
        self.assertIn("picked-object-image", candidate.edit.story_json)
        self.assertNotIn("local_object_image", json.loads(proposal_messages(self.raw, REQUEST)[1]))

    def test_wrong_digest_from_provider_and_unreadable_input_are_rejected(self):
        def invented(system, user):
            plan = json.loads(response(system, user))
            plan["operations"].append({"op": "put", "kind": "asset", "entity": {
                "id": "Image", "target_id": "CopperKey", "source_id": "picked-object-image",
                "digest": "a" * 64, "target_kind": "item", "asset_kind": "object_sprite"}})
            return json.dumps(plan)
        with self.assertRaisesRegex(ValueError, "passt nicht"):
            propose_story_change(self.raw, REQUEST, invented, image=self.image)

        def never_called(system, user):
            self.fail("Provider called with an unreadable image")

        with self.assertRaisesRegex(ValueError, "nicht lesbar"):
            propose_story_change(self.raw, REQUEST, never_called, image=LocalObjectImage(b"not png"))
