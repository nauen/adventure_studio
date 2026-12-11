from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_actors import add_actor
from adventure_studio.studio_actor_start_controls import edit_start_animation, start_animation_context
from test_native_costume_layer_writer import primitive_costume


def two_figures():
    first = primitive_costume()
    alt = replace(first, name="AnderePose", animations=(first.animations[0],))
    d = GameDocument("LayeredAsset", (scrolling_fixture(), destination_fixture()), costumes=(first, alt))
    room = d.rooms[0].name
    raw = add_actor(canonical_json(d), "ErsteFigur", first.name, room, 160, 100, "S", "")
    return add_actor(raw, "ZweiteFigur", alt.name, room, 180, 100, "S", "")


class StartAnimationControlsTest(TestCase):
    def test_selects_current_figure_and_guards_against_stale_saves(self):
        raw = two_figures()
        first = start_animation_context(raw, "ErsteFigur")
        second = start_animation_context(raw, "ZweiteFigur")
        self.assertEqual(first, ("ErsteFigur", ("walk", "gesture"), None))
        self.assertEqual(second, ("ZweiteFigur", ("walk",), None))
        with self.assertRaisesRegex(ValueError, "ausgewählten Figur laden"):
            edit_start_animation(raw, "ZweiteFigur", "walk", first)
        with self.assertRaisesRegex(ValueError, "gehört nicht"):
            edit_start_animation(raw, "ZweiteFigur", "gesture", second)
        edited = edit_start_animation(raw, "ZweiteFigur", "walk", second)
        revised = parse_document(edited)
        self.assertEqual([actor.initial_animation for actor in revised.actors], [None, "walk"])
        restored = edit_start_animation(edited, "ZweiteFigur", None,
                                         start_animation_context(edited, "ZweiteFigur"))
        self.assertEqual(restored, raw)

    def test_registered_form_uses_placement_actor_and_does_not_rewrite_it(self):
        try:
            import gradio as gr
        except ImportError:
            self.skipTest("Gradio ist für den Formularvertrag erforderlich")
        from adventure_studio.studio_actor_start_controls import build_actor_start_controls

        raw = two_figures()
        with gr.Blocks() as app:
            picker = gr.Dropdown(elem_id="native-placement-actor")
            bind = build_actor_start_controls(gr, gr.State(None), picker)
            bind(gr.Textbox())
        writers = [f for f in app.fns.values()
                   if any(getattr(component, "elem_id", None) == "native-actor-start-animation"
                          for component in f.outputs)]
        form, save = writers
        self.assertTrue(all(picker in writer.inputs and picker not in writer.outputs for writer in writers))
        first = form.fn(raw, "ErsteFigur", None)
        next_form = form.fn(raw, "ZweiteFigur", first[-1])
        self.assertEqual(next_form[0], "Startanimation für ZweiteFigur")
        self.assertEqual(next_form[1]["choices"], [("Keine Startanimation", None), ("walk", "walk")])
        self.assertEqual(form.fn(raw, "ZweiteFigur", next_form[-1]), (gr.skip(),)*4)
        edited = save.fn(raw, "ZweiteFigur", "walk", next_form[-1])[0]
        self.assertEqual([actor.initial_animation for actor in parse_document(edited).actors], [None, "walk"])

    def test_existing_actor_picker_is_not_reset_by_saving_the_same_project_roster(self):
        try:
            import gradio as gr
        except ImportError:
            self.skipTest("Gradio ist für den Formularvertrag erforderlich")
        from adventure_studio.studio_gradio import make_app

        raw = two_figures()
        app = make_app()
        picker_writers = [f for f in app.fns.values()
                          if any(getattr(c, "elem_id", None) == "native-placement-actor"
                                 for c in f.outputs)]
        self.assertEqual(len(picker_writers), 1)
        update = picker_writers[0].fn
        first, choices = update(raw, "ErsteFigur", ())
        self.assertEqual(first["value"], "ErsteFigur")
        revised = edit_start_animation(raw, "ErsteFigur", "walk",
                                         start_animation_context(raw, "ErsteFigur"))
        self.assertEqual(update(revised, "ErsteFigur", choices), (gr.skip(), gr.skip()))
        more = add_actor(revised, "DritteFigur", "AnderePose",
                           parse_document(raw).rooms[0].name, 190, 100, "S", "")
        self.assertEqual(update(more, "ZweiteFigur", choices)[0]["value"], "ZweiteFigur")
