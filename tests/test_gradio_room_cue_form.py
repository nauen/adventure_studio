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
        # A cue target must get label and choices from one callback. A
        # second queued choices-only response can clear a newly clicked cue.
        self.assertEqual(target_choices(raw, "Service", ROOM_CUE_START, None), {"__type__": "update"})
        labels, describe = handler("native_action_labels")
        def target(room, current):
            outputs = dict(zip(labels["outputs"], describe(ROOM_CUE_START, raw, room, current), strict=True))
            return outputs[components["native-action-target"]["id"]]
        self.assertEqual(target("Service", None)["choices"], [("Warnsignal", cue_id)])
        self.assertIsNone(target("Service", "StationSiren")["value"])
        self.assertEqual(target("Service", cue_id)["value"], cue_id)
        self.assertEqual(target("Control", None)["choices"], [])
        self.assertFalse(target("Service", None)["allow_custom_value"])
        outputs = dict(zip(labels["outputs"], describe(ROOM_CUE_START, raw, "Service", None), strict=True))
        self.assertFalse(outputs[components["native-action-x"]["id"]]["visible"])

        identity = next(key for caption, key in sequence_choices(raw)
                        if caption.startswith("Service / StatusPanel / Push"))
        _, condition_choices = handler("native_condition_update")
        state_values = condition_choices(raw, identity, "Service", None, None)[0]["choices"]
        self.assertIn(("Warnsignal läuft", f"native:room-cue-running:{cue_id}:running"), state_values)
        self.assertIn(("Warnsignal läuft nicht", f"native:room-cue-running:{cue_id}:stopped"), state_values)

        # Send the real selected cue ID and previously loaded true step to
        # the bound Replace callback, not a bypass through the model helper.
        alarm = next(key for caption, key in sequence_choices(raw)
                     if caption.startswith("Service / AlarmPanel / Push"))
        _, read_step = handler("native_step_update")
        loaded = read_step(raw, alarm, 2)[-2]
        _, replace = handler("native_replace_step")
        result = replace(None, raw, alarm, 2, loaded, ROOM_CUE_START, None, None,
                         cue_id, None, None, None, None, "")
        from adventure_studio.studio_sequences import sequence_steps
        native_state_id = handler("name_action")[0]["outputs"][0]
        updated = next(value for comp, value in result.items() if comp._id == native_state_id)
        self.assertEqual(sequence_steps(updated, alarm)[2], "Hintergrundablauf starten: Warnsignal")
        self.assertEqual(sequence_steps(updated, alarm)[:2], sequence_steps(raw, alarm)[:2])
        self.assertEqual(sequence_steps(updated, alarm)[3:], sequence_steps(raw, alarm)[3:])
