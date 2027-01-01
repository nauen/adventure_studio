"""Normal Studio controls exercise the same room cue model as stock exports."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, sequence_choices


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class RoomCueFormTest(unittest.TestCase):
    def test_normal_editor_creates_labels_and_only_offers_cues_in_the_current_room(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        app = make_app()
        components = {item["props"].get("elem_id"): item for item in app.config["components"]}
        self.assertIn("room-cue-editor", components)
        self.assertIn(("Spielweit", "game"), map(tuple, components["room-cue-scope"]["props"]["choices"]))
        self.assertIn(("Beim Betreten", "entry"),
                      map(tuple, components["room-cue-trigger"]["props"]["choices"]))
        self.assertIn((ROOM_CUE_START, ROOM_CUE_START),
                      map(tuple, components["native-action-kind"]["props"]["choices"]))

        def handler(name):
            dep, = [dep for dep in app.config["dependencies"]
                    if getattr(app.fns[dep["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        # A queued room/project refresh may complete after the user has
        # already typed a name. It must not publish an empty textbox value.
        view_binding, refresh = handler("view")
        handoff_output = view_binding["outputs"].index(components["room-cue-handoff"]["id"])
        repeat_output = view_binding["outputs"].index(components["room-cue-repetitions"]["id"])
        fresh = refresh(raw, "Service", None, "steps", None, None)
        self.assertEqual(fresh[1], {"__type__": "update"})
        self.assertEqual(fresh[handoff_output]["value"], "-")
        self.assertEqual(fresh[repeat_output]["value"], 1)
        room_refresh = refresh(raw, "Control", None, "steps", None, fresh[3])
        self.assertEqual(room_refresh[handoff_output], gr.skip())
        self.assertEqual(room_refresh[repeat_output], gr.skip())

        _, name_action = handler("name_action")
        raw, pick, label, _step, _state, _scope, mode, *_options, status = name_action(
            raw, "Service", None, "Warnsignal", "steps", None, "manual", fresh[3])
        self.assertEqual(mode["value"], "manual")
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
        # Restore the picker from the editor's saved identity, not just
        # skip an empty client value that may already have cleared it.
        self.assertEqual(stale[0]["value"], cue_id)
        self.assertEqual(stale[1:], (gr.skip(),) * (len(fresh) - 1))
        self.assertIsNone(fresh[0]["value"])

        entry, *_ = name_action(raw, "Service", cue_id, "Warnsignal", "steps", None, "entry", loaded)
        reopened = refresh(entry, "Service", cue_id, "steps", None, None)
        self.assertEqual(reopened[5]["value"], "entry")
        self.assertTrue(parse_document(entry).room_cues[0].start_on_entry)
        with self.assertRaisesRegex(gr.Error, "erneut auswählen"):
            name_action(raw, "Service", cue_id, "Warnsignal", "steps", None, "entry", fresh[3])
        stale_after_entry = refresh(entry, "Service", None, "steps", None, reopened[3])
        self.assertEqual(stale_after_entry[0]["value"], cue_id)
        self.assertEqual(stale_after_entry[1:], (gr.skip(),) * (len(reopened) - 1))

        # New-cue draft retains the explicitly empty selection even if a
        # passive response still carries the prior cue's ID.
        _, clear = handler("clear_cue")
        cleared = clear(entry, "Service", "steps")
        self.assertIsNone(cleared[0]["value"])
        self.assertEqual(cleared[1], "")
        stale_after_clear = refresh(entry, "Service", cue_id, "steps", None, cleared[3])
        self.assertIsNone(stale_after_clear[0]["value"])
        self.assertEqual(stale_after_clear[1:], (gr.skip(),) * (len(reopened) - 1))
        # Two rooms can both have Cue1; switching room never carries it.
        local, local_pick, *_ = name_action(entry, "Control", None, "Lokaler Ablauf",
                                           "steps", None, "manual", None)
        self.assertEqual(local_pick["value"], cue_id)
        switched = refresh(local, "Control", cue_id, "steps", None, reopened[3])
        self.assertIsNone(switched[0]["value"])
        _, select = handler("select_cue")
        newly_selected = select(local, "Control", cue_id, "steps", None, switched[3], "main")
        self.assertEqual(newly_selected[0]["value"], cue_id)
        self.assertEqual(newly_selected[1], "Lokaler Ablauf")
        # A normal append targets precisely the loaded room-local Cue1.
        append_dep, = [dep for dep in app.config["dependencies"]
                       if (components["room-cue-add"]["id"], "click") in map(tuple, dep["targets"])]
        append = app.fns[append_dep["id"]].fn
        from adventure_studio.studio_sequences import ROOM_COLOR_KIND
        with self.assertRaisesRegex(gr.Error, "abwarten"):
            append(local, "Control", cue_id, "steps", None, ROOM_COLOR_KIND, None,
                   7, None, None, "#f6dab4", loaded_snapshot=reopened[3])
        appended = append(local, "Control", cue_id, "steps", None, ROOM_COLOR_KIND, None,
                          7, None, None, "#f6dab4", loaded_snapshot=newly_selected[3])
        self.assertEqual(appended[-1], "Aktionen gespeichert: 1 Schritt.")
        saved_cues = parse_document(appended[0]).room_cues
        self.assertFalse(next(c for c in saved_cues if c.room == "Service").steps)
        color_step, = next(c for c in saved_cues if c.room == "Control").steps
        self.assertEqual((color_step.index, color_step.rgb), (7, (246, 218, 180)))

        raw, other_pick, *_ = name_action(raw, "Service", None, "Auswertung", "steps", None, "manual", None)
        target_id = other_pick["value"]
        handoff_loaded = refresh(raw, "Service", cue_id, "steps", None, None)[3]
        staged_handoff, *_ = name_action(raw, "Service", cue_id, "Warnsignal", "steps", None, "entry",
                                         handoff_loaded, "room", False, False, target_id, repetitions=3)
        reopened_handoff = refresh(staged_handoff, "Service", cue_id, "steps", None, None)
        self.assertEqual(reopened_handoff[handoff_output]["value"], target_id)
        self.assertEqual(reopened_handoff[repeat_output]["value"], 3)
        cleared, *_ = name_action(staged_handoff, "Service", cue_id, "Warnsignal", "steps", None, "entry",
                                  refresh(staged_handoff, "Service", cue_id, "steps", None, None)[3],
                                  "room", False, False, "-")
        self.assertIsNone(parse_document(cleared).room_cues[0].handoff_to)
        self.assertEqual(parse_document(cleared).room_cues[0].repetitions, 3)
        from adventure_studio.studio_sequences import remove_room_cue
        raw = remove_room_cue(raw, "Service", target_id)

        labels, describe = handler("native_action_labels")
        cue_control = components["native-action-cue"]["id"]

        def controls(room):
            updates = dict(zip(labels["outputs"], describe(ROOM_CUE_START, raw, room), strict=True))
            ordinary_target = updates[components["native-action-target"]["id"]]
            self.assertFalse(ordinary_target["visible"])
            self.assertNotIn("choices", ordinary_target)  # Only the named cue control gets new choices.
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
        change_binding, change = handler("native_replace_step")
        loaded_output = binding["outputs"].index(change_binding["inputs"][4])
        loaded = read_step(raw, alarm, 2)[loaded_output]
        def form_arguments(dependency, leading, **fields):
            # Bind operands by component ID. Hidden fields for unrelated
            # actions may be added without invalidating this cue contract.
            values = dict(zip(dependency["inputs"], leading, strict=False))
            for element, value in fields.items():
                control = components[element]["id"]
                self.assertIn(control, dependency["inputs"])
                values[control] = value
            return [values.get(control) for control in dependency["inputs"]]

        cue_operands = {
            "native-action-kind": ROOM_CUE_START,
            "native-action-target": "OtherTarget",
            "native-action-cue": cue_id,
        }
        result = change(*form_arguments(change_binding, [None, raw, alarm, 2, loaded], **cue_operands))
        native_state_id = handler("name_action")[0]["outputs"][0]
        updated = next(value for comp, value in result.items() if comp._id == native_state_id)
        self.assertEqual(sequence_steps(updated, alarm)[2], "Hintergrundablauf starten: Warnsignal")
        self.assertEqual(sequence_steps(updated, alarm)[:2], sequence_steps(raw, alarm)[:2])
        self.assertEqual(sequence_steps(updated, alarm)[3:], sequence_steps(raw, alarm)[3:])
        form = dict(zip(binding["outputs"], read_step(updated, alarm, 2), strict=True))
        self.assertEqual(form[components["native-action-cue"]["id"]]["value"], cue_id)
        add_binding, add = handler("add_with_use_source")
        output = add(*form_arguments(add_binding, [None, updated], **cue_operands, **{
            "native-room": "Service", "native-hotspot": "StatusPanel", "native-action-verb": "Pull",
        }))
        added = next(value for comp, value in output.items() if comp._id == native_state_id)
        self.assertEqual(sequence_steps(added, "Service|StatusPanel|Pull"), ("Hintergrundablauf starten: Warnsignal",))

        global_raw, global_pick, *_ = name_action(
            raw, "Service", None, "Wartungsdiagnose", "steps", None, "manual", None, "game")
        shared_id = global_pick["value"]
        _, trigger_options = handler("scope_trigger_options")
        self.assertIn(("Beim Spielstart", "game-start"), trigger_options("game", "entry")["choices"])
        self.assertEqual(trigger_options("room", "game-start")["value"], "manual")
        distinct, *_ = name_action(
            global_raw, "Service", shared_id, "Wartungsdiagnose", "steps", None, "game-start",
            refresh(global_raw, "Service", shared_id, "steps", None, None)[3], "game")
        reopened_trigger = refresh(distinct, "Service", shared_id, "steps", None, None)[5]
        self.assertEqual(reopened_trigger["value"], "game-start")
        self.assertTrue(next(item for item in parse_document(distinct).room_cues
                             if item.id == shared_id).start_on_game)

        self.assertIn(("Beim Verlassen", "exit"), trigger_options("game", "entry")["choices"])
        self.assertIn(("Beim Verlassen (sofort im Raum)", "exit"), trigger_options("room", "entry")["choices"])
        self.assertEqual(trigger_options("room", "exit")["value"], "exit")
        departing, *_ = name_action(
            distinct, "Service", shared_id, "Wartungsdiagnose", "steps", None, "exit",
            refresh(distinct, "Service", shared_id, "steps", None, None)[3], "game")
        self.assertEqual(refresh(departing, "Service", shared_id, "steps", None, None)[5]["value"],
                         "exit")
        exit_cue = next(item for item in parse_document(departing).room_cues if item.id == shared_id)
        self.assertTrue(exit_cue.start_on_exit)
        self.assertFalse(exit_cue.start_on_game)

        def shared_options(room):
            updates = dict(zip(labels["outputs"], describe(ROOM_CUE_START, global_raw, room), strict=True))
            return updates[cue_control]["choices"]

        self.assertIn(("Wartungsdiagnose (spielweit)", shared_id), shared_options("Control"))
        self.assertNotIn(("Warnsignal", cue_id), shared_options("Control"))
        self.assertIn(("Warnsignal", cue_id), shared_options("Service"))


    def test_selecting_another_routine_clears_the_previous_step_index(self):
        from adventure_studio.studio_gradio import make_app
        from queued_game_actions_scenario import fixture, ROOM, QUEUE_WAIT, QUEUE_STOP

        _, _, raw = fixture()
        cues = {cue.label: cue for cue in parse_document(raw).room_cues}
        app = make_app()
        view, = (f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == "view")
        select, = (f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == "select_cue")
        first = view(raw, ROOM, cues[QUEUE_WAIT].id, "steps", 1, None, activate=True)
        self.assertEqual(first[2]["value"], 1)
        second = select(raw, ROOM, cues[QUEUE_STOP].id, "steps", 1, first[3], "main")
        self.assertIsNone(second[2]["value"])
        self.assertEqual(second[2]["choices"][1][0], "2. Geplante Spielaktionen abbrechen")
