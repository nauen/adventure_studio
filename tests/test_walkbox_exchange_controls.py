"""The room controls never adopt a different upload from the one previewed."""
import unittest

from adventure_studio.studio_walkbox_exchange_controls import apply_upload, preview_upload

from test_studio_walkbox_exchange import payload, source


class WalkboxExchangeControlsTests(unittest.TestCase):
    def test_file_can_change_but_the_old_confirmation_cannot(self):
        raw = source()
        first, second = payload(left=24), payload(left=28)
        checked = preview_upload(raw, "Harbor", first)
        with self.assertRaisesRegex(ValueError, "Datei wurde geändert"):
            apply_upload(raw, "Harbor", second, checked)
        self.assertNotEqual(apply_upload(raw, "Harbor", first, checked), raw)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            apply_upload(raw, "Cellar", first, checked)
        altered = apply_upload(raw, "Harbor", first, checked)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            apply_upload(altered, "Harbor", first, checked)

    def test_new_file_without_review_and_missing_project_are_explicit(self):
        raw = source()
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            apply_upload(raw, "Harbor", payload(), None)
        with self.assertRaisesRegex(ValueError, "einen Raum"):
            preview_upload(None, "Harbor", payload())
