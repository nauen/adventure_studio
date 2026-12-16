"""Drawing from the live game image is distinct from an imported cursor."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_live_state_notice_scenario import PANEL, ROOM, seed


class CursorFromPlayfieldTest(TestCase):
    def test_normal_editor_saves_a_bounded_live_cursor_source(self):
        _, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Mauszeiger aus Spielbild übernehmen",
                                   None, None, None, None, 100, 54,
                                   rectangle_corner=(111, 63))
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 1)
        self.assertEqual(fields[5:7], (100, 54))
        document = parse_document(raw)
        room = next(item for item in document.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                               document.actors, document.costumes, room,
                                               inventory_rooms=document.rooms)
        self.assertIn("grabCursor(100,54,12,10);", emitted)

    def test_restore_does_not_change_input_or_pointer_visibility(self):
        from adventure_studio.scumm_cursor import RESTORE_PROJECT_CURSOR, cursor_for_export, install_cursor_restore

        _, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", RESTORE_PROJECT_CURSOR,
                                   None, None, None, None)
        document = parse_document(raw)
        cursor = cursor_for_export(document)
        self.assertEqual((cursor.x, cursor.y), (7, 6))
        room = next(item for item in document.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                               document.actors, document.costumes, room,
                                               inventory_rooms=document.rooms)
        self.assertIn("ResRoom::ASRestoreProjectCursor();", emitted)
        source, header = install_cursor_restore("    // setup the cursor", "room ResRoom {", cursor)
        self.assertIn("script ASRestoreProjectCursor();", header)
        self.assertIn("setCursorHotspot(7,6);", source)
        self.assertNotIn("cursorOn();", source)
        self.assertNotIn("userPutOn();", source)

    def test_restore_cannot_read_the_cursor_across_virtual_screen_buffers(self):
        from adventure_studio.scumm_cursor import RESTORE_PROJECT_CURSOR
        from adventure_studio.studio_sequences import sequence_playfield_context, set_sequence_playfield

        _, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", RESTORE_PROJECT_CURSOR,
                                   None, None, None, None)
        identity = f"{ROOM}|{PANEL}|Pull"
        context = sequence_playfield_context(raw, identity)
        for top, bottom in ((0, 15), (10, 90)):
            with self.subTest(top=top, bottom=bottom), self.assertRaisesRegex(ValueError, "Projektzeiger"):
                set_sequence_playfield(raw, identity, top, bottom, context)
        accepted = set_sequence_playfield(raw, identity, 0, 16, context)
        self.assertEqual(sequence_playfield_context(accepted, identity)[2], (0, 16))
