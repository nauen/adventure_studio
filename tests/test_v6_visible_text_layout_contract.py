from unittest import TestCase

from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice


class VisibleTextLayoutContract(TestCase):
    def test_room_notice_can_center_and_color_without_saving_global_defaults(self):
        step = RoomNoticeStep("RELAY", 165, 75, alignment="center", color_index=4)
        self.assertEqual(emit_room_notice(step, ""), (
            'printBegin();\nprintAt(165,75);\nprintCenter();\nprintColor(4);\n'
            'print("RELAY");\nwaitForMessage();\nprintBegin();\n'
        ))
        self.assertNotIn("printEnd", emit_room_notice(step, ""))

    def test_raster_color_zero_and_lifetime_are_independent(self):
        step = RoomNoticeStep("RELAY", 165, 108, "raster", "left", 197, imprint=False, color_index=0)
        self.assertEqual(emit_room_notice(step, ""), (
            'cursorPrintBegin();\ncursorPrintAt(165,108);\ncursorPrintLeft();\n'
            'cursorPrintClipped(197);\ncursorPrintColor(0);\ncursorPrintMumble();\ncursorPrint("RELAY");\n'
        ))

    def test_no_phantom_fields_in_positionless_and_unchanged_default(self):
        for kind in ("modal", "debug"):
            with self.assertRaises(ValueError):
                RoomNoticeStep("RELAY", presentation=kind, color_index=7)
            with self.assertRaises(ValueError):
                RoomNoticeStep("RELAY", presentation=kind, alignment="center")
        with self.assertRaises(ValueError):
            RoomNoticeStep("RELAY", color_index=256)
        self.assertEqual(emit_room_notice(RoomNoticeStep("RELAY"), ""),
                         'printBegin();\nprint("RELAY");\nwaitForMessage();\nprintBegin();\n')

    def test_existing_interaction_roundtrip_preserves_visible_options(self):
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import replace_sequence_step, sequence_step_fields
        from station_visible_text_layout_fixture import ACTIONS, PANEL, ROOM, TEXT, seed

        _, raw = seed()
        key = f"{ROOM}|{PANEL}|Open"
        self.assertNotIn('"color_index":', raw)
        for i, (kind, x, y, alignment, color) in enumerate(ACTIONS):
            raw = replace_sequence_step(raw, key, i, kind, None, None,
                                        f"color:{color}" if color is not None else "text-default",
                                        None, x, y, alignment or "S", TEXT)
            fields = sequence_step_fields(raw, key, i)
            self.assertEqual(fields[3], f"color:{color}" if color is not None else None)
            self.assertEqual(fields[7], alignment or "S")
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertIn('"color_index":7', raw.replace(" ", ""))
        [cue] = [row for row in parse_document(raw).interaction_sequences
                 if (row.room, row.hotspot_id, row.verb) == (ROOM, PANEL, "Open")]
        self.assertEqual([step.color_index for step in cue.steps], [7, 4, None, 3])
