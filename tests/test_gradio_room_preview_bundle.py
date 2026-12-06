"""One read-only refresh handles the visual room panel; folded images stay idle."""
import importlib.util
import unittest

from adventure_studio.studio_project import parse_studio_project
from station_actor_draw_order_fixture import input_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class RoomPreviewBundleTest(unittest.TestCase):
    def test_closed_renderers_skip_and_reopen_uses_the_current_selection(self):
        from adventure_studio.studio_gradio import make_app
        import gradio as gr

        app = make_app()
        ids = {getattr(c, "elem_id", None): c._id for c in app.blocks.values()}
        images = {ids[key] for key in ("native-workspace-image", "native-background-preview",
                                     "native-hotspot-preview", "native-arrival-preview",
                                     "native-walkbox-preview")}
        watchers = [f for f in app.fns.values() if (ids["native-room"], "change") in f.targets
                    and any(c._id in images for c in f.outputs)]
        self.assertEqual(len(watchers), 1, "Selecting a room should not launch five separate image refreshes")
        callback = watchers[0]
        self.assertEqual(callback.show_progress_on, [], "Read-only preview must not update hidden spinners")
        self.assertEqual(images, {c._id for c in callback.outputs} & images)
        _, raw = parse_studio_project(input_project())
        folded = callback.fn("deliberately not a project", "Service", "background", "StatusPanel", 1, False, None)
        self.assertEqual(folded[:-1], (gr.skip(),) * (len(callback.outputs)-1))
        self.assertIsNone(folded[-1])
        reopened = callback.fn(raw, "Service", "background", "StatusPanel", 1, True, None)
        by_id = dict(zip((c._id for c in callback.outputs), reopened, strict=True))
        self.assertEqual(by_id[ids["native-workspace-context"]], "Service")
        self.assertEqual(by_id[ids["native-background-preview"]].size, (320, 200))
        stable = callback.fn(raw, "Service", "background", "StatusPanel", 1, True, reopened[-1])
        self.assertEqual(stable[:-1], (gr.skip(),) * (len(callback.outputs)-1))
        next_object = callback.fn(raw, "Service", "background", "AlarmPanel", 1, True, reopened[-1])
        updated = dict(zip((c._id for c in callback.outputs), next_object, strict=True))
        self.assertEqual(updated[ids["native-background-preview"]], gr.skip())
        self.assertNotEqual(updated[ids["native-hotspot-preview"]], gr.skip())
