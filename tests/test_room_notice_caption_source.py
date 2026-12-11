"""A normal room notice can read the existing saved-text resource at display time."""
from unittest import TestCase

from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice


class SavedTextNoticeTests(TestCase):
    def test_native_insertion_keeps_literal_percent_prefix_suffix_and_positions(self):
        step = RoomNoticeStep("Status at 50%: ", 24, 80, suffix="!", caption_name="Condition")
        self.assertEqual(emit_room_notice(step, ""), (
            'printBegin();\nprintAt(24,80);\nprintLeft();\n'
            'print("Status at 50%%: %s{ASCaption_Condition}!");\nwaitForMessage();\nprintBegin();\n'
        ))
        self.assertIn('print("%s{ASCaption_Condition}");', emit_room_notice(RoomNoticeStep("", caption_name="Condition"), ""))

    def test_insertion_uses_known_buffer_max_and_only_the_room_notice_channel(self):
        for kw in ({"caption_name": "A", "value_name": "B"}, {"caption_name": "a}"},
                   {"caption_name": "A", "presentation": "modal"}, {"caption_name": "A", "suffix": "a" * 243}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                RoomNoticeStep("x", **kw)
        self.assertIsNotNone(RoomNoticeStep("x" * 242, caption_name="A"))

    def test_normal_editor_persists_selected_text_and_declares_only_existing_names(self):
        from check_v6_room_notice_caption_source import NAME, PANEL, POSITION, PREFIX, ROOM, SUFFIX, seed
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import replace_sequence_step, sequence_step_fields

        story, raw = seed()
        identity = f"{ROOM}|{PANEL}|Pull"
        with self.assertRaisesRegex(ValueError, "vorhandenen Textwert"):
            replace_sequence_step(raw, identity, 0, "Raummeldung anzeigen", "caption:Missing", SUFFIX,
                                  None, None, *POSITION, subtitle=PREFIX)
        edited = replace_sequence_step(raw, identity, 0, "Raummeldung anzeigen", "caption:" + NAME,
                                       SUFFIX, None, None, *POSITION, subtitle=PREFIX)
        saved_story, reopened = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(story, saved_story)
        self.assertEqual(sequence_step_fields(reopened, identity, 0)[1:3], ("caption:" + NAME, SUFFIX))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f'print("Status (100%%): %s{{ASCaption_{NAME}}}.");', emitted)
