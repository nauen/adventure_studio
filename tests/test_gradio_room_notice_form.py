"""Verify direct and selected interaction editing use the real text controls."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_room_notice import RASTER_TEXT_KIND, ROOM_NOTICE_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields, sequence_steps
from examples.build_station import EXAMPLE, author_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class RoomNoticeFormTest(unittest.TestCase):
    def setUp(self):
        from adventure_studio.studio_gradio import make_app

        self.callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}

    def call(self, name, prefix, fields):
        event = self.callbacks[name]
        inputs = {widget.elem_id for widget in event.inputs if widget.elem_id}
        self.assertLessEqual(fields.keys(), inputs)
        args = [fields.get(widget.elem_id) for widget in event.inputs]
        args[:len(prefix)] = prefix
        return event.fn(*args)

    def form(self, raw, identity, index):
        event = self.callbacks["native_step_update"]
        return {getattr(widget, "elem_id", None): value
                for widget, value in zip(event.outputs, event.fn(raw, identity, index), strict=True)}

    def changed(self, name, prefix, **fields):
        values = {
            "native-action-kind": ROOM_NOTICE_KIND,
            "native-action-subtitle": "wrong",
            "native-action-x": 320, "native-action-y": 100,
            "native-notice-text": "RELAY",
            "native-raster-imprint": True,
        } | fields
        return self.call(name, prefix, values)[self.callbacks[name].outputs[0]]

    def test_notice_has_an_independent_draft_and_round_trips_both_positions(self):
        import gradio as gr

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        labels = self.callbacks["native_action_labels"]
        updates = {getattr(c, "elem_id", None): update
                   for c, update in zip(labels.outputs, labels.fn(ROOM_NOTICE_KIND, raw, "Service"), strict=True)}
        for id in ("native-action-subtitle", "native-action-x", "native-action-y", "native-action-actor"):
            self.assertFalse(updates[id]["visible"])
        self.assertTrue(updates["native-action-target"]["visible"])
        self.assertFalse(updates["native-verb-availability"]["visible"])

        for verb, x, y, expected in (("Pull", 120, 76, "Raummeldung (120, 76): RELAY"),
                                    ("Close", None, None, "Raummeldung: RELAY")):
            raw = self.changed("add_with_use_source", [None, raw, "Service", "StatusPanel", verb],
                               **{"native-notice-x": x, "native-notice-y": y})
            self.assertEqual(sequence_steps(raw, f"Service|StatusPanel|{verb}"), (expected,))

        loaded = self.callbacks["native_step_update"]
        key = "Service|StatusPanel|Pull"
        pulled = self.form(raw, key, 0)
        closed = self.form(raw, "Service|StatusPanel|Close", 0)
        self.assertEqual(tuple(pulled[x] for x in ("native-notice-text", "native-notice-x", "native-notice-y")),
                         ("RELAY", 120, 76))
        self.assertEqual(tuple(closed[x] for x in ("native-notice-text", "native-notice-x", "native-notice-y")),
                         ("RELAY", None, None))
        selected = self.callbacks["native_replace_step"].inputs[4]
        snapshot = loaded.fn(raw, key, 0)[loaded.outputs.index(selected)]
        self.assertEqual(loaded.fn(raw, key, 0, snapshot), (gr.skip(),) * len(loaded.outputs))
        edited = self.changed("native_replace_step", [None, raw, key, 0, snapshot],
                              **{"native-notice-text": "RELAY READY", "native-notice-x": 120,
                                 "native-notice-y": 76, "native-raster-alignment": "center",
                                 "native-action-target": "color:7"})
        restored = self.form(edited, key, 0)
        self.assertEqual(restored["native-notice-text"], "RELAY READY")
        self.assertEqual(restored["native-raster-alignment"], "center")
        self.assertEqual(restored["native-action-target"]["value"], "color:7")
        self.assertEqual(self.form(edited, "Service|StatusPanel|Close", 0)["native-action-target"]["value"],
                         "text-default")

        raster = {"native-action-kind": RASTER_TEXT_KIND, "native-notice-text": "CAPTION",
                  "native-notice-x": 120, "native-notice-y": 76, "native-raster-alignment": "center"}
        for value, expected in (("", None), ("0", 0), (" -18 ", -18)):
            with self.subTest(edge=value):
                project = self.changed("add_with_use_source", [None, raw, "Service", "StatusPanel", "LookAt"],
                                       **raster, **{"native-raster-clip": value})
                identity = "Service|StatusPanel|LookAt"
                self.assertEqual(sequence_step_fields(project, identity, 0)[4], expected)
                self.assertEqual(self.form(project, identity, 0)["native-raster-clip"],
                                 "" if expected is None else str(expected))
        with self.assertRaisesRegex(gr.Error, "ganze Zahl"):
            self.changed("add_with_use_source", [None, raw, "Service", "StatusPanel", "LookAt"],
                         **raster, **{"native-raster-clip": "1.5"})

    def test_bound_is_restored_for_notice_and_speech_only_on_the_selected_step(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = self.changed("add_with_use_source", [None, raw, "Service", "StatusPanel", "Pull"],
                           **{"native-raster-clip": "194", "native-notice-x": 120, "native-notice-y": 76})
        key = "Service|StatusPanel|Pull"
        self.assertEqual(self.form(raw, key, 0)["native-raster-clip"], "194")
        raw = self.changed("add_with_use_source", [None, raw, "Service", "StatusPanel", "Close"],
                           **{"native-action-kind": "Gesprochene Zeile", "native-action-subtitle": "Ready",
                              "native-speech-position": "left", "native-speech-x": 24, "native-speech-y": 88,
                              "native-speech-right": "130"})
        key = "Service|StatusPanel|Close"
        self.assertEqual(self.form(raw, key, 0)["native-speech-right"], "130")
        self.assertEqual(self.form(raw, key, 0)["native-raster-clip"], "")

    def test_numeric_notice_add_replace_and_reopen_use_named_value(self):
        from station_live_state_notice_scenario import PANEL, POSITION, PREFIX, ROOM, SUFFIX, VARIABLE, seed

        _, raw = seed()
        fields = {"native-notice-text": PREFIX, "native-notice-x": POSITION[0], "native-notice-y": POSITION[1],
                  "native-notice-value": "var:" + VARIABLE, "native-notice-suffix": SUFFIX}
        raw = self.changed("add_with_use_source", [None, raw, ROOM, PANEL, "Pull"], **fields)
        key = f"{ROOM}|{PANEL}|Pull"
        restored = self.form(raw, key, 1)
        self.assertEqual(restored["native-notice-text"], PREFIX)
        self.assertEqual(restored["native-notice-value"]["value"], "var:" + VARIABLE)
        self.assertEqual(restored["native-notice-suffix"], SUFFIX)

        load = self.callbacks["native_step_update"]
        snapshot = load.fn(raw, key, 1)[load.outputs.index(self.callbacks["native_replace_step"].inputs[4])]
        edited = self.changed("native_replace_step", [None, raw, key, 1, snapshot],
                              **(fields | {"native-notice-suffix": " kPa"}))
        self.assertEqual(sequence_step_fields(edited, key, 1)[2], " kPa")

    def test_selected_step_saves_and_reopens_live_name_parts(self):
        from adventure_studio.scumm_room_notice import NoticePart
        from station_live_state_notice_scenario import PANEL, ROOM, seed

        _, raw = seed()
        key = f"{ROOM}|{PANEL}|Pull"
        replace = self.callbacks["native_replace_step"]
        load = self.callbacks["native_step_update"]
        snapshot = load.fn(raw, key, 0)[load.outputs.index(replace.inputs[4])]
        parts = (NoticePart("verb-name", "Open"), NoticePart("text", ": "),
                 NoticePart("object-name", PANEL), NoticePart("actor-name", "Ego"))
        fields = {"native-action-kind": ROOM_NOTICE_KIND, "native-notice-text": ""}
        args = [fields.get(widget.elem_id) for widget in replace.inputs]
        args[:5] = [None, raw, key, 0, snapshot]
        # The composer publishes its draft and selection immediately before its preview.
        # Do not assume the draft is the action form's last input: MIDI has its own field.
        preview = next(i for i, widget in enumerate(load.outputs)
                       if widget.elem_id == "room-notice-part-preview")
        draft = load.outputs[preview - 2]
        args[replace.inputs.index(draft)] = parts
        edited = replace.fn(*args)[replace.outputs[0]]
        restored = self.form(edited, key, 0)
        self.assertEqual(sequence_step_fields(edited, key, 0)[9], parts)
        self.assertEqual(restored["room-notice-part-preview"],
                         "[Aktionsname: Öffnen]: [Objektname: Alarm quittieren][Figurenname: Spielfigur]")
