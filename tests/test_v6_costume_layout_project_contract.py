"""Next integration gate: editing a project must preserve both imported COST fields."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from test_native_costume_layer_writer import primitive_costume


class CostumeLayoutProjectAcceptance(TestCase):
    def test_project_reopen_retains_signed_layer_advance_and_mirror(self):
        baseline = primitive_costume()
        first, *rest = baseline.frames
        mixed = replace(baseline, mirror_west=True,
                        frames=(replace(first, advance_x=6, advance_y=-3), *rest))
        d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()), costumes=(mixed,))
        persisted = canonical_json(d)
        restored = parse_document(persisted)
        self.assertEqual(restored.costumes, (mixed,))
        self.assertEqual(canonical_json(restored), persisted)

    def test_legacy_defaults_need_no_new_project_keys(self):
        baseline = primitive_costume()
        d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()), costumes=(baseline,))
        saved = canonical_json(d)
        self.assertNotIn('"mirror_west"', saved)
        self.assertNotIn('"advance_x"', saved)
        self.assertNotIn('"advance_y"', saved)
        self.assertEqual(parse_document(saved).costumes, (baseline,))
