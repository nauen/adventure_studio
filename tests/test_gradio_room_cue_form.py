"""Normal Studio controls exercise the same room cue model as stock exports."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, sequence_choices


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class RoomCueFormTest(unittest.TestCase):
    def test_normal_editor_creates_labels_and_only_offers_cues_in_the_current_room(self):
        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        app = make_app()
        components = {item["props"].get("elem_id"): item for item in app.config["components"]}
        self.assertIn("room-cue-editor", components)
        self.assertIn((ROOM_CUE_START, ROOM_CUE_START),
                      map(tuple, components["native-action-kind"]["props"]["choices"]))

        def handler(name):
            dep, = [dep for dep in app.config["dependencies"]
                    if getattr(app.fns[dep["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        # A queued room/project refresh may complete after the user has
        # already typed a name. It must not publish an empty textbox value.
        _, refresh = handler("view")
        fresh = refresh(raw, "Service", None, "steps", None, None)
        self.assertEqual(fresh[1], {"__type__": "update"})

        _, name_action = handler("name_action")
        raw, pick, label, _step, _state, status = name_action(raw, "Service", None, "Warnsignal", "steps", None)
        self.assertEqual(label, "Warnsignal")
        self.assertEqual(status, "Hintergrundablauf gespeichert.")
        cue_id = pick["value"]
        # Editing its name is also independent of choosing the cleanup panel.
        loaded = refresh(raw, "Service", cue_id, "steps", None, None)[3]
        switched = refresh(raw, "Service", cue_id, "on_cancel", None, loaded)
        self.assertEqual(switched[1], {"__type__": "update"})
        # native.change can carry the old, empty picker value after saving
        # the new cue and updating the editor's server-side snapshot.
        stale = refresh(raw, "Service", None, "steps", None, loaded)
        self.assertEqual(stale, ({"__type__": "update"},) * 4)
        self.assertNotIn("value", fresh[0])

        _, target_choices = handler("refresh_action_target_options")
        # The named cue uses a real choice, not the shared free-text
        # action operand. Changing kind no longer repurposes that control.
        self.assertEqual(target_choices(raw, "Service", ROOM_CUE_START, None), {"__type__": "update"})
        labels, describe = handler("native_action_labels")
        cue_control = components["native-action-cue"]["id"]

        def controls(room):
            updates = dict(zip(labels["outputs"], describe(ROOM_CUE_START, raw, room), strict=True))
            self.assertFalse(updates[components["native-action-target"]["id"]]["visible"])
            self.assertFalse(updates[components["native-action-x"]["id"]]["visible"])
            return updates[cue_control]

        self.assertEqual(controls("Service")["choices"], [("Warnsignal", cue_id)])
        # A late action-kind response must not clear a selection the author
        # has already made, or restore a previously selected cue.
        self.assertNotIn("value", controls("Service"))
        self.assertEqual(controls("Control")["choices"], [])

        identity = next(key for caption, key in sequence_choices(raw)
                        if caption.startswith("Service / StatusPanel / Push"))
        _, condition_choices = handler("native_condition_update")
        state_values = condition_choices(raw, identity, "Service", None, None)[0]["choices"]
        self.assertIn(("Warnsignal läuft", f"native:room-cue-running:{cue_id}:running"), state_values)
        self.assertIn(("Warnsignal läuft nicht", f"native:room-cue-running:{cue_id}:stopped"), state_values)

        # Exercise the actual editor callbacks, including a deliberately
        # stale value in the now hidden general-purpose target.
        from adventure_studio.studio_sequences import sequence_steps
        alarm = next(key for caption, key in sequence_choices(raw)
                     if caption.startswith("Service / AlarmPanel / Push"))
        binding, read_step = handler("native_step_update")
        loaded = read_step(raw, alarm, 2)[-2]
        _, change = handler("native_replace_step")
        result = change(None, raw, alarm, 2, loaded, ROOM_CUE_START, None, None,
                        "OtherTarget", None, None, None, None, "", cue_id, "", None, None)
        native_state_id = handler("name_action")[0]["outputs"][0]
        updated = next(value for comp, value in result.items() if comp._id == native_state_id)
        self.assertEqual(sequence_steps(updated, alarm)[2], "Hintergrundablauf starten: Warnsignal")
        self.assertEqual(sequence_steps(updated, alarm)[:2], sequence_steps(raw, alarm)[:2])
        self.assertEqual(sequence_steps(updated, alarm)[3:], sequence_steps(raw, alarm)[3:])
        form = dict(zip(binding["outputs"], read_step(updated, alarm, 2), strict=True))
        self.assertEqual(form[components["native-action-cue"]["id"]]["value"], cue_id)
        _, add = handler("add_with_use_source")
        output = add(None, updated, "Service", "StatusPanel", "Pull", ROOM_CUE_START, None,
                     None, "OtherTarget", None, None, None, None, "", None, None, None, None, cue_id, "", None, None)
        added = next(value for comp, value in output.items() if comp._id == native_state_id)
        self.assertEqual(sequence_steps(added, "Service|StatusPanel|Pull"), ("Hintergrundablauf starten: Warnsignal",))
