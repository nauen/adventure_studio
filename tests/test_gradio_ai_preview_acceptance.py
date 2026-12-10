"""Normal Studio preview boundary, without an external provider call."""
from importlib.util import find_spec
import json
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from adventure_studio.story_document import parse_story_document

STATION = Path("examples/station_story.json")
REQUEST = "Platziere einen Wartungshinweis neben dem Statuspanel."
ITEM = "ServiceMaintenanceNote"
OPERATIONS = json.dumps({"operations": [
    {"op": "put", "kind": "item", "entity": {
        "id": ITEM, "name": "Wartungshinweis", "description": "Erst Druck messen.",
        "scene_id": "Service", "role": "decoration"}},
    {"op": "put", "kind": "placement", "entity": {"item_id": ITEM, "x": 52, "y": 105}},
]})


@skipUnless(find_spec("gradio"), "test needs the regular Studio dependencies")
class StudioAIPreviewAcceptance(TestCase):
    def test_existing_normal_callbacks_preview_and_accept_additive_change(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        raw = STATION.read_text()
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        preview, confirm = (callbacks[name].fn for name in ("propose_ai", "confirm"))
        with patch("adventure_studio.ai_provider.generate_openai_operations", return_value=OPERATIONS) as provider:
            pending, report = preview(raw, REQUEST)
        self.assertIn("noch nicht übernommen", report)
        self.assertIn(f"item {ITEM}", report)
        self.assertIn(f"placement {ITEM}", report)
        sent = json.loads(provider.call_args.args[1])
        self.assertEqual(sent["request"], REQUEST)
        self.assertNotIn(ITEM, {item.id for item in parse_story_document(raw).items})
        saved, cleared, *controls, accepted = confirm(raw, pending)
        self.assertIsNone(cleared)
        self.assertIn("ÜBERNOMMEN", accepted)
        story = parse_story_document(saved)
        [item] = [row for row in story.items if row.id == ITEM]
        [place] = [row for row in story.placements if row.item_id == ITEM]
        self.assertEqual((item.scene_id, item.description, place.x, place.y),
                         ("Service", "Erst Druck messen.", 52, 105))
        with self.assertRaises(gr.Error):
            confirm(saved, pending)

        invalid = '{"operations":[{"op":"put","kind":"placement","entity":{"item_id":"Absent","x":1,"y":1}}]}'
        with patch("adventure_studio.ai_provider.generate_openai_operations", return_value=invalid):
            with self.assertRaises(gr.Error):
                preview(raw, REQUEST)
