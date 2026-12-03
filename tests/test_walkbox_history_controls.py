"""History callback bindings preserve accepted project state and explicit file loads."""
import unittest

from adventure_studio.studio_walkbox_history import WalkboxHistory, undo_walkbox_edit
from adventure_studio.studio_walkbox_history_controls import WalkboxHistoryControls

from test_studio_walkbox_exchange import source
from test_studio_walkbox_history import set_flags


class GradioStub:
    SKIP = object()
    Error = ValueError

    @staticmethod
    def skip():
        return GradioStub.SKIP


class Event:
    def __call__(self, fn, inputs, outputs, **settings):
        self.fn, self.inputs, self.outputs, self.settings = fn, inputs, outputs, settings


class WalkboxHistoryControlsTests(unittest.TestCase):
    def controller(self):
        ctrl = WalkboxHistoryControls.__new__(WalkboxHistoryControls)
        ctrl.gr = GradioStub()
        ctrl.state = object()
        return ctrl

    def test_tracker_appends_history_atomically_to_original_callback_results(self):
        raw = source()
        state = WalkboxHistory()
        control = self.controller()
        event = Event()
        control.track(event, lambda given, room, flags: (set_flags(given, flags), room),
                      ["before", "room", "flag"], ["result", "report"])
        self.assertIs(event.inputs[-1], control.state)
        self.assertIs(event.outputs[-1], control.state)
        self.assertEqual(event.settings["concurrency_id"], "box-routes-editor")
        changed, report, history = event.fn(raw, "Harbor", 128, state)
        self.assertEqual(report, "Harbor")
        self.assertEqual(undo_walkbox_edit(history, changed, "Harbor")[0], raw)
        self.assertIs(event.fn(raw, "Harbor", 0, state)[-1], GradioStub.SKIP)

    def test_confirmation_result_does_not_clear_history_until_native_project_changes(self):
        control = self.controller()
        event = Event()
        project = object()
        control.reset_on_load(event, lambda path: ("report", source() if path == "accepted" else GradioStub.SKIP),
                              ["file"], ["public report", project], project)
        self.assertEqual(event.fn(None), (GradioStub.SKIP,) * 3)
        self.assertIs(event.fn("needs-confirmation")[-1], GradioStub.SKIP)
        self.assertEqual(event.fn("accepted")[-1], WalkboxHistory())
