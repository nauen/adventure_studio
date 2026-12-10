"""Bounds and failure behavior for the prepared puzzle-code snapshot."""
from types import SimpleNamespace
from unittest import TestCase

from adventure_studio.scumm_glyph_code_copy import GlyphCodeSource, glyph_code_copy_commands
from adventure_studio.scumm_state_grid import StateGrid
from adventure_studio.scumm_state_lists import StateList


class GlyphCodeCopyContract(TestCase):
    def test_selected_row_is_independent_of_neighboring_rows(self):
        doc = SimpleNamespace(state_lists=(), state_grids=(StateGrid("Codes", "Code", ((65, 66), (67, 68)), True),))
        source = GlyphCodeSource("Codes", 2)
        self.assertEqual(source.values(doc), (67, 68))
        self.assertIn("ASStateGrid_Codes[1,ASGlyphCodeIndex]", "\n".join(glyph_code_copy_commands(source, 2, "Hint")))
        with self.assertRaises(ValueError):
            GlyphCodeSource("Codes", 3).values(doc)

    def test_real_renderer_limit_and_bad_bytes_do_not_mutate_previous_text(self):
        doc = SimpleNamespace(state_lists=(StateList("Letters", "Code", (65, 255), True),), state_grids=())
        source = GlyphCodeSource("Letters")
        commands = glyph_code_copy_commands(source, len(source.values(doc)), "Hint")
        code = "\n".join(commands)
        for condition in ("ASGlyphCodeByte == 0", "ASGlyphCodeByte == 255", "ASGlyphCodeSize >= 269",
                          "ASGlyphCodeSize = -1", "while (ASGlyphCodeIndex < 2)"):
            self.assertIn(condition, code)
        self.assertLess(code.index("if (ASGlyphCodeSize >= 0)"), code.index("dimChar(ASCaption_Hint,ASGlyphCodeSize);"))
        self.assertIn("ASCaption_Hint[ASGlyphCodeSize] = 0;", code)
        with self.assertRaises(ValueError):
            glyph_code_copy_commands(source, 0, "Hint")
        with self.assertRaises(ValueError):
            source.values(SimpleNamespace(state_lists=(StateList("Letters", "Code", (65,)),), state_grids=()))


    def test_maximum_native_list_width_checks_only_through_first_overflow_cell(self):
        code = "\n".join(glyph_code_copy_commands(GlyphCodeSource("Letters"), 32768, "Hint"))
        self.assertIn("while (ASGlyphCodeIndex < 270)", code)
        self.assertNotIn("32768", code)
