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
