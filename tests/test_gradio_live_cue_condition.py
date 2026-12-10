"""Normal Studio action callbacks keep condition operands on reopen."""
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND
from adventure_studio.scumm_project import parse_document
from check_v6_live_cue_condition import verify
from station_live_cue_condition_fixture import CUE, CURRENT, NEEDED, ROOM, seed


@skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
class LiveCueConditionFormTest(TestCase):
    def test_guard_selected_replaced_and_reopened_via_registered_controls(self):
        from adventure_studio.studio_gradio import make_app

        _, raw = seed()
        app = make_app()
        components = {item["props"].get("elem_id"): item for item in app.config["components"]}
        [cue] = [row for row in parse_document(raw).room_cues if row.label == CUE]
        button = components["room-cue-replace"]["id"]
        comparison = components["room-cue-comparison"]["id"]
        [handler] = [app.fns[dep["id"]] for dep in app.config["dependencies"]
                     if any(target[0] == button and target[1] == "click" for target in dep["targets"])]
        editor_fields = {"room-cue-action": CONTINUE_CUE_KIND, "room-cue-target": "var:" + CURRENT,
                         "room-cue-source": "var:" + NEEDED, "room-cue-comparison": "=="}
        active = {getattr(widget, "elem_id", None) for widget in handler.inputs}
        self.assertLessEqual(editor_fields.keys(), active)
        values = [editor_fields.get(getattr(widget, "elem_id", None)) for widget in handler.inputs]
        values[:5] = [raw, ROOM, cue.id, "steps", 1]
        updated = handler.fn(*values)[0]
        verify(updated)

        [selected] = [app.fns[dep["id"]] for dep in app.config["dependencies"]
                      if comparison in dep["outputs"]
                      and getattr(app.fns[dep["id"]].fn, "__name__", "") == "selected"]
        reopened = {getattr(widget, "elem_id", None): value
                    for widget, value in zip(selected.outputs, selected.fn(updated, ROOM, cue.id, "steps", 1), strict=True)}
        self.assertEqual(reopened["room-cue-action"], CONTINUE_CUE_KIND)
        self.assertEqual(reopened["room-cue-target"]["value"], "var:" + CURRENT)
        self.assertEqual(reopened["room-cue-source"]["value"], "var:" + NEEDED)
        self.assertEqual(reopened["room-cue-comparison"]["value"], "==")
        self.assertFalse(reopened["room-cue-value"]["visible"])
