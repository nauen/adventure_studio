from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.scumm_room_notice import NoticePart, RoomNoticeStep, emit_room_notice
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields, sequence_steps
from check_v6_composed_room_notice import PANEL, PARTS, ROOM, seed


class ComposedRoomNoticeTest(TestCase):
    def test_roundtrip_keeps_one_notice_with_ordered_fragments_and_live_values(self):
        story, raw = seed()
        reopened_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, reopened_story)
        self.assertEqual(raw, reopened)
        document = parse_document(reopened)
        notice, = next(s.steps for s in document.interaction_sequences
                       if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))
        self.assertEqual(notice.parts, PARTS)
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Pull", 0)[9], PARTS)
        self.assertIn("[ReactorPressure]/[Battery]% [Maintenance]", sequence_steps(reopened, f"{ROOM}|{PANEL}|Pull")[0])
        self.assertIn("Battery", game_variable_names(document))
        byte_for = lambda c: 128 if c == "ö" else ord(c)
        self.assertIn(r'print("H\x80he (100%%): %i{ASGameVar_ReactorPressure}/%i{ASGameVar_Battery}%% %s{ASCaption_Maintenance}");',
                      emit_room_notice(notice, "", byte_for))
        self.assertNotIn('"parts"', seed(composed=False)[1])

    def test_uses_classic_expanded_channel_budget_and_never_treats_literal_as_code(self):
        empty = RoomNoticeStep("", parts=(NoticePart("text", 'Style "%n{Object}"'),))
        self.assertIn(r'print("Style \"%%n{Object}\"");', emit_room_notice(empty, ""))
        okay = (NoticePart("text", "x" * 220), NoticePart("caption", "T"),
                NoticePart("number", "X"), NoticePart("number", "Y"))
        self.assertEqual(sum(p.worst_case_bytes() for p in okay), 511)
        self.assertEqual(RoomNoticeStep("", parts=okay).parts, okay)
        with self.assertRaisesRegex(ValueError, "511 SCUMM-Textbytes"):
            RoomNoticeStep("", parts=okay + (NoticePart("text", "x"),))
        for kind, value in (("number", "X};quote"), ("caption", "x-invalid"), ("raw", "a")):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                NoticePart(kind, value)
        with self.assertRaises(ValueError):
            RoomNoticeStep("altes Format", parts=okay)
        with self.assertRaises(ValueError):
            RoomNoticeStep("", presentation="modal", parts=okay)

    def test_export_allocates_latin_glyphs_from_all_composed_notice_inputs(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from adventure_studio.scumm_live_caption import SetCaptionValueStep
        from adventure_studio.scumm_toolchain import _voice_charset

        document = parse_document(seed()[1])
        sequence = next(s for s in document.interaction_sequences
                        if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))
        notice = RoomNoticeStep("", parts=(NoticePart("text", "Tür: "),
                                           NoticePart("caption", "Maintenance")))
        replacement = replace(sequence, steps=(SetCaptionValueStep("Maintenance", "Flöte"), notice))
        edited = replace(document, interaction_sequences=tuple(
            replacement if item == sequence else item for item in document.interaction_sequences))
        with TemporaryDirectory() as work:
            folder = Path(work)
            font = folder / "test-font.ttf"
            font.touch()
            with (patch.dict("os.environ", {"ADVENTURE_STUDIO_LATIN_FONT": str(font)}),
                  patch("adventure_studio.scumm_toolchain._tool", return_value=folder / "char"),
                  patch("adventure_studio.scumm_language_package.build_language_package")):
                glyphs = _voice_charset(edited, folder, folder)
            self.assertIsNotNone(glyphs)
            self.assertIn(f'T\\x{glyphs.byte_for("ü"):02x}r:', emit_room_notice(notice, "", glyphs.byte_for))
            self.assertIn(f'Fl\\x{glyphs.byte_for("ö"):02x}te',
                          replacement.steps[0].scummc(glyphs.byte_for))

    def test_unknown_text_value_is_not_silently_exposed_or_duplicate_declared(self):
        document = parse_document(seed()[1])
        seq = next(s for s in document.interaction_sequences
                   if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))
        broken = replace(seq, steps=(RoomNoticeStep("", parts=(NoticePart("caption", "Missing"),)),))
        with self.assertRaisesRegex(ValueError, "vorhandenen Textwert"):
            canonical_json(replace(document, interaction_sequences=tuple(
                broken if s is seq else s for s in document.interaction_sequences)))
