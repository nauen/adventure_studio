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
