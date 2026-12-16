"""Normal Studio download distinguishes project evidence from player files."""
import importlib.util
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class PlayerPackageFormTest(unittest.TestCase):
    def test_player_checkbox_selects_the_export_type_and_filename(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        handler = next(entry for entry in app.fns.values()
                       if getattr(entry.fn, "__name__", "") == "native_game")
        self.assertEqual(handler.inputs[-1].elem_id, "native-game-player-package")
        self.assertFalse(handler.inputs[-1].value)
        with patch("adventure_studio.studio_gradio.export_native_project",
                   side_effect=lambda _raw, _compiler, target, **kw: target) as export:
            for checked, name in ((False, "adventure.zip"), (True, "adventure-spiel.zip")):
                path = handler.fn("raw", "/tmp/compiler", True, "story", None, False, False, False, checked)
                self.assertEqual(path.rsplit("/", 1)[-1], name)
                self.assertEqual(export.call_args.kwargs["story_raw"], "story")
                self.assertEqual(export.call_args.kwargs["player_package"], checked)
