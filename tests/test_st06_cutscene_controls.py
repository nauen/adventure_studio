from contextlib import nullcontext
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, sentinel

from adventure_studio.studio_cutscene_controls import bind_cutscene_preview
from adventure_studio.studio_cutscene_preview import cutscene_preview


class CutsceneControlsTests(TestCase):
    def test_preview_follows_the_existing_selection_and_reopened_project(self):
        gr = SimpleNamespace(HTML=Mock(return_value=sentinel.preview), on=Mock())
        raw = SimpleNamespace(change=sentinel.native_changed)
        selection = SimpleNamespace(change=sentinel.selected_changed)
        self.assertIs(bind_cutscene_preview(gr, raw, selection), sentinel.preview)
        gr.on.assert_called_once_with([raw.change, selection.change], cutscene_preview,
                                      [raw, selection], [sentinel.preview], show_progress="hidden",
                                      trigger_mode="always_last")
        self.assertIn("Wähle eine vorhandene Interaktion", gr.HTML.call_args.kwargs["value"])

    def test_reorder_updates_normal_step_and_undo_cannot_cross_selection(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from adventure_studio.studio_cutscene_controls import build_cutscene_reorder
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import sequence_choices
        from examples.build_station import EXAMPLE, author_project

        with TemporaryDirectory() as work:
            _, document = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        identity, = (value for _, value in sequence_choices(document)
                     if value.startswith("Airlock|EvacuationPanel|Push"))
        raw, pick = sentinel.project, sentinel.step
        selection = SimpleNamespace(change=Mock())
        earlier, later, undo = (Mock() for _ in range(3))
        gr = SimpleNamespace(Row=nullcontext,
                             Button=Mock(side_effect=(earlier, later, undo)),
                             State=Mock(return_value=sentinel.undo_record),
                             update=lambda **kwargs: kwargs, Error=ValueError)
        loaded, form = sentinel.loaded_step_identity, sentinel.form
        outputs = [raw, pick, loaded, form]

        def publish(changed, picked, pos):
            return {raw: changed, pick: pos, loaded: (picked, pos), form: f"Schritt {pos}"}

        build_cutscene_reorder(gr)(raw, selection, pick, outputs, publish)
        apply, inputs, event_outputs = later.click.call_args.args
        self.assertEqual(inputs, [raw, selection, pick])
        self.assertEqual(event_outputs, [*outputs, sentinel.undo_record, undo])
        self.assertEqual(later.click.call_args.kwargs["concurrency_id"], "native-step-editor")
        changed = apply(document, identity, 4)
        self.assertEqual((changed[pick], changed[loaded], changed[form]), (5, (identity, 5), "Schritt 5"))
        self.assertEqual(changed[undo], {"interactive": True})
        record = changed[sentinel.undo_record]
        revert = undo.click.call_args.args[0]
        self.assertEqual(revert(changed[raw], identity, record),
                         {raw: document, pick: 4, loaded: (identity, 4), form: "Schritt 4",
                          sentinel.undo_record: None, undo: {"interactive": False}})
        with self.assertRaisesRegex(ValueError, "diese Szene"):
            revert(changed[raw], "Service|StatusPanel|Close", record)
        reset = selection.change.call_args.args[0]
        self.assertEqual(reset(), (None, {"interactive": False}))
