from unittest import TestCase

from adventure_studio.scumm_inspection_watches import NativeInspectionWatches, inspection_watch_groups


class NativeInspectionWatchesTests(TestCase):
    def setUp(self):
        self.watches = NativeInspectionWatches.from_selection(
            "Service|StatusPanel|Open", ("Pressure", "HatchMode"), "9a7b3cd2e1f0")

    def snapshot(self, first, second):
        a, b = (point.marker for point in self.watches.points)
        return [f"DEBUG: AS-DIAG {a} before {first[0]}",
                f"DEBUG: AS-DIAG {b} before {first[1]}",
                f"DEBUG: AS-DIAG {a} after {second[0]}",
                f"DEBUG: AS-DIAG {b} after {second[1]}"]

    def test_multiple_visits_are_kept_separate(self):
        log = self.snapshot((0, -4), (2, 1)) + self.snapshot((2, 1), (6, 8))
        self.assertEqual(inspection_watch_groups(log, self.watches),
                         ((("Pressure", 0, 2), ("HatchMode", -4, 1)),
                          (("Pressure", 2, 6), ("HatchMode", 1, 8))))

    def test_rejects_mixed_incomplete_or_duplicate_measurements(self):
        log = self.snapshot((0, 0), (1, 2))
        for bad in ([log[0], log[2], log[1], log[3]], log[:-1], log + log[:1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                inspection_watch_groups(bad, self.watches)
        with self.assertRaisesRegex(ValueError, "nur einmal"):
            NativeInspectionWatches.from_selection("Service|StatusPanel|Open",
                                                   ("Pressure", "Pressure"), "9a7b3cd2e1f0")

    def test_ordinary_native_continue_prompt_follows_both_reads(self):
        before = self.watches.marker_commands("before", "  ")
        after = self.watches.after_commands("Testpunkt", [(0, 0, 0), (255, 255, 255)], "  ")
        self.assertEqual(before.count(" before "), 2)
        self.assertEqual(after.count(" after "), 2)
        self.assertLess(after.index("ASGameVar_Pressure"), after.index("ASGameVar_HatchMode"))
        self.assertLess(after.index("ASGameVar_HatchMode"), after.index('Testpunkt'))
        self.assertEqual(after.count("Testpunkt"), 1)
