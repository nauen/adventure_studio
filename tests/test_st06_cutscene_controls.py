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
