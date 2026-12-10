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


    def test_regular_model_roundtrip_and_references_for_both_shapes(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_glyph_code_copy import CAPTION_COPY_KIND, glyph_code_choices
        from adventure_studio.scumm_live_caption import caption_value_names
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import (append_sequence_step, save_state_list,
                                                       set_sequence_skippable)
        from check_v6_glyph_code_copy import PANEL, ROOM, source

        _, raw = source()
        self.assertIn(("Werteliste: Signalcode", "list:List1"), glyph_code_choices(parse_document(raw)))
        self.assertIn(("Wertetabelle: Archivbrett · Zeile 2", "grid:Grid1:2"), glyph_code_choices(parse_document(raw)))
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", CAPTION_COPY_KIND,
                                   "grid:Grid1:2", None, "Hint", None)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Close", True)
        doc = parse_document(raw)
        self.assertIn("Hint", caption_value_names(doc))
        self.assertEqual(raw, canonical_json(doc))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms,
                                               state_lists=doc.state_lists, state_grids=doc.state_grids)
        self.assertIn("ASStateGrid_Grid1[1,ASGlyphCodeIndex]", emitted)
        self.assertEqual(emitted.count("dimChar(ASCaption_Hint,ASGlyphCodeSize);"), 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", CAPTION_COPY_KIND,
                                   "list:List1", None, "Hint", None)
        with self.assertRaisesRegex(ValueError, "Zeichencode-Format"):
            save_state_list(raw, "List1", "Signalcode", [65, 66, 49, 52])
