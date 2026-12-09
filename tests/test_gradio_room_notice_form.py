"""Verify direct and selected interaction editing use the notice fields."""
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
    def test_notice_has_an_independent_draft_and_round_trips_both_positions(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        labels = callbacks["native_action_labels"]
        updates = {getattr(c, "elem_id", None): update
                   for c, update in zip(labels.outputs, labels.fn(ROOM_NOTICE_KIND, raw, "Service"), strict=True)}
        for id in ("native-action-subtitle", "native-action-x", "native-action-y",
                   "native-action-target", "native-action-actor"):
            self.assertFalse(updates[id]["visible"])
        self.assertFalse(updates["native-verb-availability"]["visible"])
        self.assertTrue(any(isinstance(widget, gr.Group) and update.get("visible")
                            for widget, update in zip(labels.outputs, labels.fn(ROOM_NOTICE_KIND, raw, "Service"))))

        add = callbacks["add_with_use_source"]
        # Hidden legacy fields contain deliberately conflicting coordinates and text.
        for verb, x, y, expected in (("Pull", 120, 76, "Raummeldung (120, 76): RELAY"),
                                    ("Close", None, None, "Raummeldung: RELAY")):
            result = add.fn(None, raw, "Service", "StatusPanel", verb, ROOM_NOTICE_KIND,
                            None, None, None, 25, 320, 100, "S", "wrong",
                            None, None, None, None, None, None, None, None, None, None,
                            "RELAY", x, y, "unchanged", None, "default", None,
                            None, None, [], None, None, "")
            raw = result[add.outputs[0]]
            self.assertEqual(sequence_steps(raw, f"Service|StatusPanel|{verb}"), (expected,))

        loaded = callbacks["native_step_update"]
        form = loaded.fn(raw, "Service|StatusPanel|Pull", 0)
        def notice_values(values):
            mapped = {getattr(widget, "elem_id", None): value
                      for widget, value in zip(loaded.outputs, values, strict=True)}
            return tuple(mapped[name] for name in ("native-notice-text", "native-notice-x", "native-notice-y"))

        self.assertEqual(notice_values(form), ("RELAY", 120, 76))
        self.assertEqual(notice_values(loaded.fn(raw, "Service|StatusPanel|Close", 0)), ("RELAY", None, None))
        self.assertEqual(loaded.fn(raw, "Service|StatusPanel|Pull", 0, form[-4]),
                         (gr.skip(),) * len(form))
        replace = callbacks["native_replace_step"]
        edited = replace.fn(None, raw, "Service|StatusPanel|Pull", 0, form[-4], ROOM_NOTICE_KIND,
                            None, None, None, 25, 320, 100, "S", "wrong", None,
                            "RELAY READY", 120, 76, "unchanged", None, "default", None,
                            None, None, [], None, None, "")[replace.outputs[0]]
        self.assertEqual(sequence_steps(edited, "Service|StatusPanel|Pull"),
                         ("Raummeldung (120, 76): RELAY READY",))

        # Blank means no override, not native coordinate zero. Both must reopen
        # through the registered editor callback without converting one to the other.
        for value, expected in (("", None), ("0", 0), (" -18 ", -18)):
            with self.subTest(edge=value):
                result = add.fn(None, raw, "Service", "StatusPanel", "LookAt", RASTER_TEXT_KIND,
                                None, None, None, None, None, None, "S", "",
                                None, None, None, None, None, None, None, None, None, None,
                                "CAPTION", 120, 76, "unchanged", None, "center", value,
                                None, None, [], None, None, "")
                project = result[add.outputs[0]]
                identity = "Service|StatusPanel|LookAt"
                self.assertEqual(sequence_step_fields(project, identity, 0)[4], expected)
                restored = {widget.elem_id: field for widget, field in
                            zip(loaded.outputs, loaded.fn(project, identity, 0), strict=True)}
                self.assertEqual(restored["native-raster-clip"], "" if expected is None else str(expected))
        with self.assertRaisesRegex(gr.Error, "ganze Zahl"):
            add.fn(None, raw, "Service", "StatusPanel", "LookAt", RASTER_TEXT_KIND,
                   None, None, None, None, None, None, "S", "",
                   None, None, None, None, None, None, None, None, None, None,
                   "CAPTION", 120, 76, "unchanged", None, "center", "1.5",
                   None, None, [], None, None, "")


    def test_numeric_notice_add_replace_and_reopen_use_named_value(self):
        from adventure_studio.studio_gradio import make_app
        from station_live_state_notice_scenario import PANEL, POSITION, PREFIX, ROOM, SUFFIX, VARIABLE, seed

        _, raw = seed()
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        add, load = callbacks["add_with_use_source"], callbacks["native_step_update"]
        form = (ROOM_NOTICE_KIND, None, None, None, None, None, None, "S", "",
                *([None] * 10), PREFIX, *POSITION, "unchanged", None, "default", None,
                None, None, [], None, "var:" + VARIABLE, SUFFIX)
        result = add.fn(None, raw, ROOM, PANEL, "Pull", *form)
        raw = result[add.outputs[0]]
        key = f"{ROOM}|{PANEL}|Pull"
        restored = load.fn(raw, key, 1)
        fields = {getattr(widget, "elem_id", None): value
                  for widget, value in zip(load.outputs, restored, strict=True)}
        self.assertEqual(fields["native-notice-text"], PREFIX)
        self.assertEqual(fields["native-notice-value"]["value"], "var:" + VARIABLE)
        self.assertEqual(fields["native-notice-suffix"], SUFFIX)

        replace = callbacks["native_replace_step"]
        edited = replace.fn(None, raw, key, 1, restored[-4], *form[:9], None,
                            *form[19:-1], " kPa")[replace.outputs[0]]
        self.assertEqual(sequence_step_fields(edited, key, 1)[2], " kPa")
