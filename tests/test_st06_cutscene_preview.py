from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from adventure_studio.studio_cutscene_preview import cutscene_preview
from adventure_studio.studio_cutscene_timing import CutsceneMoment
from adventure_studio.studio_cutscene_view import CutsceneCard, CutsceneTrack


class CutscenePreviewTests(TestCase):
    def test_wait_has_no_duration_and_relative_start_stays_exact(self):
        tracks = (CutsceneTrack("Kamera", (
            CutsceneCard(CutsceneMoment(3, "Kamera", 0, Decimal("1.125"), None, "wait_camera"),
                         '<Pilotin> & Kamera'),
            CutsceneCard(CutsceneMoment(5, "Kamera", 1, Decimal("0"), Decimal("2.50"), None), 'Halt'),
        )),)
        with patch("adventure_studio.studio_cutscene_preview.cutscene_tracks", return_value=tracks):
            result = cutscene_preview("raw", "sequence")
        self.assertIn('value="4" data-step-index="3"', result)
        self.assertIn("&lt;Pilotin&gt; &amp; Kamera", result)
        self.assertIn("Abschnitt 1, +1,125 s · Wartet auf die Kamera", result)
        self.assertIn("Abschnitt 2, +0 s · Dauer: 2,5 s", result)
        self.assertEqual(result.count("Dauer:"), 1)

    def test_empty_selection_explains_how_to_open_preview(self):
        self.assertIn("Wähle eine vorhandene Interaktion", cutscene_preview(None, None))
