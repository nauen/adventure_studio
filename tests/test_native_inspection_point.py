from unittest import TestCase

from adventure_studio.scumm_native_inspection import NativeInspectionPoint


class NativeInspectionPointTest(TestCase):
    def test_reads_same_game_value_on_both_sides_of_the_selected_interaction(self):
        point = NativeInspectionPoint("Workshop|Fuse|Use", "FuseStatus", "lighthouse01")
        before = point.marker_commands("before", " ")
        after = point.after_commands("Werkstatt: Draht eingesetzt", [(0, 0, 0), (255, 255, 255)], " ")
        self.assertIn('dbgPrint("AS-DIAG lighthouse01 before %i{ASGameVar_FuseStatus}");', before)
        self.assertIn('dbgPrint("AS-DIAG lighthouse01 after %i{ASGameVar_FuseStatus}");', after)
        self.assertIn('sysPrint("Werkstatt: Draht eingesetzt");', after)
        self.assertLess(after.index("dbgPrint("), after.index("sysPrint("))
        self.assertNotIn("Workshop|Fuse|Use", before + after)

    def test_never_treats_invalid_or_untrusted_data_as_source_syntax(self):
        for variable in (None, "", "X); giveItem(", "X[0]"):
            with self.subTest(variable=variable), self.assertRaises(ValueError):
                NativeInspectionPoint("Any", variable, "lighthouse01")
        with self.assertRaises(ValueError):
            NativeInspectionPoint("Any", "Safe", '"\nstopObject')
        with self.assertRaises(ValueError):
            NativeInspectionPoint("Any", "Safe", "lighthouse01").marker_commands("other", "")

    def test_reads_more_than_one_completed_visit_without_using_other_sessions(self):
        from adventure_studio.scumm_native_inspection import inspection_value_pairs
        point = NativeInspectionPoint("Any", "Safe", "lighthouse01")
        lines = [
            "DEBUG: AS-DIAG stale0000000 before 5\n",
            "DEBUG: AS-DIAG lighthouse01 before -12\n",
            "DEBUG: AS-DIAG lighthouse01 after 3\n",
            "DEBUG: AS-DIAG lighthouse01 before 3\n",
            "DEBUG: AS-DIAG lighthouse01 after 9\n",
        ]
        self.assertEqual(inspection_value_pairs(lines, point), ((-12, 3), (3, 9)))
        with self.assertRaisesRegex(ValueError, "vollständiger Messpunkt"):
            inspection_value_pairs(lines[:2], point)
        with self.assertRaisesRegex(ValueError, "Reihenfolge"):
            inspection_value_pairs([lines[2], lines[1]], point)
