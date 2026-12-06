"""Both reference paths must prove the correct acknowledged alarm artwork."""
import unittest

from adventure_studio.scumm_station_probe import acknowledgement_visible


class StationRoomCueRegressionContractTest(unittest.TestCase):
    def test_existing_unedited_alarm_receives_the_original_strict_latch_check(self):
        old = {"panels": {"alarm": 1024, "status": 1024}, "panel_covers": {"alarm": 0, "status": 0}}
        self.assertTrue(acknowledgement_visible(old))
        self.assertFalse(acknowledgement_visible(old, alarm_stopped=True))

    def test_edited_alarm_requires_positive_cover_and_visible_status(self):
        stopped = {"panels": {"alarm": 0, "status": 1024}, "panel_covers": {"alarm": 784, "status": 0}}
        self.assertTrue(acknowledgement_visible(stopped, alarm_stopped=True))
        self.assertFalse(acknowledgement_visible(stopped))
        clipped = {**stopped, "panel_covers": {"alarm": 700, "status": 0}}
        self.assertFalse(acknowledgement_visible(clipped, alarm_stopped=True))
        self.assertTrue(acknowledgement_visible(clipped, alarm_stopped=True, settled=False))
        partly_visible_status = {**stopped, "panels": {"alarm": 0, "status": 644}}
        self.assertFalse(acknowledgement_visible(partly_visible_status, alarm_stopped=True))
        self.assertTrue(acknowledgement_visible(partly_visible_status, alarm_stopped=True, settled=False))
        missing = {**stopped, "panel_covers": {"alarm": 0, "status": 0}}
        self.assertFalse(acknowledgement_visible(missing, alarm_stopped=True))
        covered_status = {**stopped, "panels": {"alarm": 0, "status": 0}}
        self.assertFalse(acknowledgement_visible(covered_status, alarm_stopped=True))
