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

    def test_registered_gradio_refresh_does_not_restore_an_earlier_picture(self):
        try:
            import gradio as gr
        except ImportError:
            self.skipTest("Gradio ist für den Formularvertrag erforderlich")
        from adventure_studio.studio_costume_layout_controls import build_costume_layout_controls

        baseline = primitive_costume()
        first, *rest = baseline.frames
        mixed = replace(baseline, mirror_west=True,
                        frames=(replace(first, advance_x=6, advance_y=-3), *rest))
        d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()), costumes=(mixed,))
        raw = canonical_json(d)
        with gr.Blocks() as app:
            build_costume_layout_controls(gr, gr.State(None), gr.Dropdown())
        callbacks = {v.fn.__name__: v for v in app.fns.values()}
        options = callbacks["choices_for"].fn
        opened, choices = options(raw, mixed.name, None, ())
        self.assertEqual(opened["value"], first.id)
        self.assertEqual(options(raw, mixed.name, first.id, choices), (gr.skip(), gr.skip()))
        fill = callbacks["form"]
        front = next(iter(rest)).id
        self.assertEqual(fill.fn(raw, mixed.name, front, None)[-1][:2], (mixed.name, front))
        self.assertTrue(all(c.elem_id != "native-costume-layout-frame" for c in fill.outputs
                            if hasattr(c, "elem_id")))

    def test_registered_startup_form_only_uses_the_selected_figure(self):
        try:
            import gradio as gr
        except ImportError:
            self.skipTest("Gradio ist für den Formularvertrag erforderlich")
        from adventure_studio.studio_actors import add_actor
        from adventure_studio.studio_gradio import make_app

        baseline = primitive_costume()
        distinct = replace(baseline, name="AnderePose", animations=(baseline.animations[0],))
        d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()),
                         costumes=(baseline, distinct))
        room = d.rooms[0].name
        raw = add_actor(canonical_json(d), "ErsterActor", baseline.name, room, 160, 100, "S", "")
        raw = add_actor(raw, "ZweiterActor", distinct.name, room, 180, 100, "S", "")
        app = make_app()
        writers = [f for f in app.fns.values() if
                   any(getattr(component, "elem_id", None) == "native-actor-initial-animation"
                       for component in f.outputs)]
        self.assertEqual(len(writers), 1)
        form = writers[0].fn
        first, _, prior = form(raw, "ErsterActor", None)
        second, _, current = form(raw, "ZweiterActor", prior)
        self.assertIn(("gesture", "gesture"), first["choices"])
        self.assertEqual(second["choices"], [("Keine Startanimation", None), ("walk", "walk")])
        self.assertEqual(form(raw, "ZweiterActor", current), (gr.skip(),) * 3)
        save, = (f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == "save_initial_animation")
        with self.assertRaisesRegex(gr.Error, "aktuell ausgewählten"):
            save(raw, "ZweiterActor", "walk", prior)
        revised = parse_document(save(raw, "ZweiterActor", "walk", current)[0])
        self.assertEqual([actor.initial_animation for actor in revised.actors], [None, "walk"])
