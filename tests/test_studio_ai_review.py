import json
from pathlib import Path
import unittest

from adventure_studio.studio_ai_review import (change_field, check_selection, checked_proposal,
                                               generate_review)
from adventure_studio.studio_service import accept_proposal

SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story_chain.json").read_text()


def payload():
    model = json.loads(SAMPLE)["story"]
    key, badge = model["items"]
    first, second = model["puzzles"]
    return {"operations": [
        {"op": "put", "kind": "item", "entity": {**key, "scene_id": "Cellar"}},
        {"op": "put", "kind": "item", "entity": {**badge, "scene_id": "Harbor"}},
        {"op": "put", "kind": "puzzle", "entity": {**first, "requires": ["Badge"]}},
        {"op": "put", "kind": "puzzle", "entity": {**second, "requires": ["Key"]}},
        {"op": "put", "kind": "placement", "entity": {"item_id": "Badge", "x": 374, "y": 108}},
        {"op": "put", "kind": "scene", "entity": {**model["scenes"][2], "title": "NICHT übernehmen"}},
    ]}


class AIReviewTest(unittest.TestCase):
    def draft(self):
        return generate_review(SAMPLE, "Tausche beide Schlüsselrollen.", lambda *_: json.dumps(payload()))

    def test_select_edit_then_accept_only_checked_operations(self):
        draft, text = self.draft()
        self.assertIn('["Key"] → ["Badge"]', text)
        self.assertIn("NICHT übernehmen", text)
        with self.assertRaises(ValueError):
            check_selection(SAMPLE, draft, [])
        with self.assertRaises(ValueError):
            check_selection(SAMPLE, draft, ["0"])
        original = check_selection(SAMPLE, draft, list("01234"))
        revised = change_field(draft, "4", "x", "386")
        with self.assertRaises(ValueError):
            checked_proposal(SAMPLE, revised, list("01234"), original)
        checked = check_selection(SAMPLE, revised, list("01234"))
        with self.assertRaises(ValueError):
            checked_proposal(SAMPLE, revised, list("012345"), checked)
        final = accept_proposal(SAMPLE, checked_proposal(SAMPLE, revised, list("01234"), checked))
        story = json.loads(final)["story"]
        self.assertEqual(next(p for p in story["placements"] if p["item_id"] == "Badge")["x"], 386)
        self.assertEqual(next(s for s in story["scenes"] if s["id"] == "Archive")["title"], "Archiv")
        self.assertEqual(next(p for p in story["puzzles"] if p["id"] == "OpenCellar")["requires"], ["Badge"])
        with self.assertRaises(ValueError):
            checked_proposal(final, revised, list("01234"), checked)

    def test_edit_cannot_retarget_or_supply_wrong_field_type(self):
        draft, _ = self.draft()
        for field, value in (("item_id", "Key"), ("x", "true")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                change_field(draft, "4", field, value)
