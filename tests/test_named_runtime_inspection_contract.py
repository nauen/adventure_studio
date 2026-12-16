from unittest import TestCase

from named_runtime_inspection_witness import observed_pair


class NamedRuntimeInspectionContractTest(TestCase):
    def test_selects_current_run_and_keeps_real_signed_values(self):
        trace = (
            "DEBUG: AS-DIAG stale0000000 before 5\n"
            "DEBUG: normal reference message\n"
            "DEBUG: AS-DIAG light001test before -12\n"
            "DEBUG: AS-DIAG light001test after 3\n"
        )
        self.assertEqual(observed_pair(trace, "light001test"), (-12, 3))

    def test_rejects_missing_duplicate_reordered_and_out_of_range_values(self):
        for entries in (("after 3",), ("after 3", "before -1"),
                        ("before 0", "after 1", "after 1"), ("before 2147483648", "after 1")):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                observed_pair("\n".join(f"DEBUG: AS-DIAG light001test {e}" for e in entries), "light001test")
