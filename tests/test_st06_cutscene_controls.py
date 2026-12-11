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
        from adventure_studio.studio_cutscene_controls import bind_cutscene_reorder
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import sequence_choices
        from examples.build_station import EXAMPLE, author_project

        with TemporaryDirectory() as work:
            _, document = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        identity, = (value for _, value in sequence_choices(document)
                     if value.startswith("Airlock|EvacuationPanel|Push"))
        raw, pick = sentinel.project, sentinel.step
        selection = SimpleNamespace(change=Mock())
        earlier, later, undo = (SimpleNamespace(click=Mock()) for _ in range(3))
        gr = SimpleNamespace(Row=nullcontext,
                             Button=Mock(side_effect=(earlier, later, undo)),
                             State=Mock(return_value=sentinel.undo_record),
                             update=lambda **kwargs: kwargs, Error=ValueError)
        bind_cutscene_reorder(gr, raw, selection, pick)
        apply, inputs, outputs = later.click.call_args.args
        self.assertEqual(inputs, [raw, selection, pick])
        self.assertEqual(outputs, [raw, pick, sentinel.undo_record, undo])
        changed, pos, record, button = apply(document, identity, 4)
        self.assertEqual((pos, button["interactive"]), (5, True))
        revert = undo.click.call_args.args[0]
        self.assertEqual(revert(changed, identity, record), (document, 4, None, {"interactive": False}))
        with self.assertRaisesRegex(ValueError, "diese Szene"):
            revert(changed, "Service|StatusPanel|Close", record)
        reset = selection.change.call_args.args[0]
        self.assertEqual(reset(), (None, {"interactive": False}))
