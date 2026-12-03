import unittest

from scripts.audit_scummc_tool_options import read_option_declarations


class TestToolOptionInventory(unittest.TestCase):
    def test_reads_ranges_case_and_source_lines_without_commented_entries(self):
        content = """
/* { "retired", SCC_PARAM_FLAG, 0, 1, &old }, */
{ "I", SCC_PARAM_STR_LIST, 0, 0, &include }, // include paths
  { "cw", SCC_PARAM_INT, 1, 1000*64, &width },
"""
        declarations = read_option_declarations(content)
        self.assertEqual([(d["flag"], d["line"]) for d in declarations], [("-I", 3), ("-cw", 4)])
        self.assertEqual(declarations[-1]["declared_max"], "1000*64")

    def test_duplicate_flags_need_explicit_disambiguation(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            read_option_declarations('{ "A", SCC_PARAM_FLAG, 0, 1, &b },\n'
                                     '{ "A", SCC_PARAM_FLAG, 0, 1, &c },\n')
