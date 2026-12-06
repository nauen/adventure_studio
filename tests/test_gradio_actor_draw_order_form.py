"""Normal Studio action callbacks preserve the authored actor draw order."""
import importlib.util
import unittest

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_steps
from station_actor_draw_order_fixture import ACTOR, KIND, PANEL, ROOM, TARGETS, input_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ActorDrawOrderFormTest(unittest.TestCase):
    def test_select_add_save_and_reopen_have_the_same_actor_and_layer(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in app.fns.values()}
        story, raw = parse_studio_project(input_project())

        def fields(bound, result):
            return {getattr(control, "elem_id", None): update
                    for control, update in zip(bound.outputs, result, strict=True)}

        refresh = callbacks["native_room_update"]
        room_id = next(c._id for c in refresh.inputs if getattr(c, "elem_id", None) == "native-room")
        self.assertIn((room_id, "change"), refresh.targets)
        first_room_change = next(cb for cb in app.fns.values() if (room_id, "change") in cb.targets)
        self.assertIs(first_room_change, refresh, "Preview callbacks must not delay interaction choices")
        self.assertTrue(refresh.queue)
        room = refresh.fn(raw, ROOM, KIND, "Tool", "Tool", None, None)
        self.assertIn(PANEL, room[0]["choices"])
        self.assertEqual(room[0]["value"], "AlarmPanel")
        preserved = refresh.fn(raw, ROOM, KIND, PANEL, PANEL, ACTOR, None)
        self.assertEqual(preserved[0]["value"], PANEL)
        self.assertEqual(preserved[1]["value"], PANEL)
        self.assertEqual(preserved[2]["value"], ACTOR)
        ego = refresh.fn(raw, ROOM, "Gesprochene Zeile", PANEL, None, None, None)
        self.assertIsNone(ego[2]["value"])
        select = callbacks["native_choose_sequence"]
        labels = callbacks["native_action_labels"]
        controls = fields(labels, labels.fn(KIND, raw, ROOM))
        self.assertTrue(controls["native-action-amount"]["visible"])
        self.assertEqual(controls["native-action-actor"]["label"], "Figur")
        self.assertFalse(controls["native-action-x"]["visible"])
        self.assertFalse(controls["native-action-face-direction"]["visible"])

        refresh_actor = callbacks["native_transfer_actor_choices"].fn
        valid = refresh_actor(raw, ROOM, KIND, "SpeakerTechnician")
        self.assertIn((ACTOR, ACTOR), valid["choices"])
        self.assertNotIn("value", valid, "A late choice refresh must not restore the previously selected actor")
        ego = refresh_actor(raw, ROOM, "Gesprochene Zeile", None)
        self.assertNotIn("value", ego)
        invalid = refresh_actor(raw, ROOM, KIND, "NotAnActorHere")
        self.assertEqual(invalid["value"], "SpeakerTechnician")

        add = callbacks["add_with_use_source"]
        for verb, layer in TARGETS.items():
            result = add.fn(None, raw, ROOM, PANEL, verb, KIND, ACTOR, None, None,
                            layer, None, None, None, "", None, None, None, None, None)
            raw = result[add.outputs[0]]
            self.assertEqual(sequence_steps(raw, f"{ROOM}|{PANEL}|{verb}"),
                             (f"Zeichenreihenfolge {ACTOR}: {layer}",))
        reopened_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(reopened_story, story)
        for verb, layer in TARGETS.items():
            chosen = fields(select, select.fn(reopened, f"{ROOM}|{PANEL}|{verb}", ROOM))
            self.assertEqual(chosen["native-condition-selection"], f"{ROOM} / {PANEL} / {verb}")
            self.assertEqual(chosen["native-action-amount"], layer)
            self.assertEqual(chosen["native-action-actor"]["value"], ACTOR)
