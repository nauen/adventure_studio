"""Opening the timed action must not asynchronously overwrite the author's numbers."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class AnimationMarkerDraftTest(unittest.TestCase):
    def test_wait_labels_do_not_schedule_another_write_of_numbers(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.studio_sequences import WAIT_ANIMATION_MARKER_KIND

        app = make_app()
        handlers = {getattr(f.fn, "__name__", ""): f.fn for f in app.fns.values()}
        label_updates = handlers["native_action_labels"](WAIT_ANIMATION_MARKER_KIND, None, "Service", None)
        self.assertEqual(label_updates[0]["label"], "Erreichte Animationsmarker")
        self.assertEqual(label_updates[1]["label"], "Maximale Wartezeit (Sekunden)")
        self.assertNotIn("value", label_updates[0])
        self.assertNotIn("value", label_updates[1])
        self.assertEqual(handlers["native_action_initial_values"](WAIT_ANIMATION_MARKER_KIND), (gr.skip(),) * 4)

    def test_hidden_animation_cannot_block_a_step_that_does_not_use_it(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import WAIT_ANIMATION_MARKER_KIND
        from station_wait_animation_marker_fixture import input_project

        _, native = parse_studio_project(input_project())
        handlers = {getattr(f.fn, "__name__", ""): f.fn for f in make_app().fns.values()}
        labels = handlers["native_action_labels"]
        for kind in (WAIT_ANIMATION_MARKER_KIND, "Raumfarbe setzen"):
            with self.subTest(kind=kind):
                hidden = labels(kind, native, "Service", None)[7]
                self.assertFalse(hidden["visible"])
                # Gradio pre-processes even a hidden input. If the preceding
                # actor's 'init' is in flight, it is irrelevant to this step.
                picker = gr.Dropdown(choices=["gesture"], allow_custom_value=hidden["allow_custom_value"])
                self.assertEqual(picker.preprocess("init"), "init")
        animation = labels("Actor animieren", native, "Service", None)[7]
        self.assertTrue(animation["visible"])
        self.assertFalse(animation["allow_custom_value"])
        update = handlers["native_actor_update"]
        self.assertIsNone(update(native, "ServiceBeacon", WAIT_ANIMATION_MARKER_KIND, "init")[0]["value"])
        self.assertEqual(update(native, "ServiceBeacon", "Actor animieren", "init")[0]["value"], "gesture")
