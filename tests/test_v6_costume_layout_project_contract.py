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

    def test_normal_editor_changes_chosen_anchor_without_losing_other_fields(self):
        from adventure_studio.studio_actors import costume_layout_context, set_costume_layout

        baseline = primitive_costume()
        first, *rest = baseline.frames
        mixed = replace(baseline, mirror_west=True,
                        frames=(replace(first, advance_x=6, advance_y=-3), *rest))
        d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()), costumes=(mixed,))
        raw = canonical_json(d)
        choices, context = costume_layout_context(raw, mixed.name, first.id)
        self.assertEqual(choices, tuple(f.id for f in mixed.frames))
        self.assertEqual(context[4:], (6, 3, True))
        edited = set_costume_layout(raw, mixed.name, first.id, first.offset_x + 4,
                                    first.offset_y, 6, 3, True, context)
        reopened = parse_document(edited).costumes[0]
        self.assertEqual(reopened, replace(mixed, frames=(replace(mixed.frames[0],
                                                                 offset_x=first.offset_x+4), *rest)))
        with self.assertRaisesRegex(ValueError, "geändert"):
            set_costume_layout(edited, mixed.name, first.id, 0, 0, 6, 3, True, context)

        _, context = costume_layout_context(edited, mixed.name, first.id)
        limit = set_costume_layout(edited, mixed.name, first.id, 0, 0, 0, 32768, False, context)
        self.assertEqual(parse_document(limit).costumes[0].frames[0].advance_y, -32768)
        with self.assertRaisesRegex(ValueError, "16-Bit"):
            set_costume_layout(edited, mixed.name, first.id, 0, 0, 0, 32769, True, context)
        with self.assertRaisesRegex(ValueError, "ganze Pixelwerte"):
            set_costume_layout(edited, mixed.name, first.id, 0.1, 0, 0, 0, True, context)
