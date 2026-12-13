"""A named resource is a different cursor source from the visible screen."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, VERB = "Service", "StatusPanel", "Pull"
KIND = "Mauszeiger aus Objektbild übernehmen"


class ObjectImageCursorTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_select_foreign_image_without_room_change_or_screen_capture(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, VERB, KIND, None, None,
                                   "Control::Tool", 0, 3, 5)
        raw = append_sequence_step(raw, ROOM, PANEL, VERB, "Projektzeiger wiederherstellen",
                                   None, None, None, None)
        _, saved = parse_studio_project(canonical_studio_project(self.story, raw))
        fields = sequence_step_fields(saved, f"{ROOM}|{PANEL}|{VERB}", 0)
        self.assertEqual((fields[0], fields[3:7]), (KIND, ("Control::Tool", 0, 3, 5)))
        doc = parse_document(saved)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        body = emitted.split("case Pull:", 1)[1].split("return;", 1)[0]
        self.assertIn("object Control::Tool;", emitted)
        self.assertIn("setCursorImage(Control::Tool,Control);", body)
        self.assertIn("setCursorHotspot(3,5);", body)
        self.assertIn("setCursorTransparency(0);", body)
        self.assertIn("ResRoom::ASRestoreProjectCursor();", body)
        self.assertNotIn("grabCursor", body)
        self.assertNotIn("startRoom", body)
        self.assertNotIn("userPut", body)

    def test_rejects_an_unknown_foreign_image(self):
        with self.assertRaises(ValueError):
            append_sequence_step(self.raw, ROOM, PANEL, VERB, KIND, None, None,
                                 "Control::Missing", 0, 3, 5)

    def test_skip_replays_unfinished_named_cursor_effects_in_order(self):
        from adventure_studio.studio_sequences import set_sequence_skippable

        raw = append_sequence_step(self.raw, ROOM, PANEL, VERB, "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, VERB, KIND, None, None,
                                   "Control::Tool", 0, 3, 5)
        raw = append_sequence_step(raw, ROOM, PANEL, VERB, "Projektzeiger wiederherstellen",
                                   None, None, None, None)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|{VERB}", True)
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        override = emitted.split("case Pull:", 1)[1].split("override", 1)[1].split("return;", 1)[0]
        self.assertRegex(override, r"(?s)ASCommittedSteps < 1.*setCursorImage\(Control::Tool,Control\);"
                                   r".*ASCommittedSteps < 2.*ASRestoreProjectCursor\(\);")

    def test_validates_clickpoint_and_active_native_buffer(self):
        from adventure_studio.scumm_cursor import ObjectImageCursorStep
        rooms = parse_document(self.raw).rooms
        with self.assertRaisesRegex(ValueError, "Klickpunkt"):
            ObjectImageCursorStep("Control::Tool", 16, 5).image(rooms, ROOM)
        with self.assertRaisesRegex(ValueError, "aktive Spielbild"):
            ObjectImageCursorStep("Control::Tool").image(rooms, ROOM, (4, 75))

    def test_native_encoded_limit_uses_named_frame_not_another_object(self):
        from struct import pack
        from adventure_studio.scumm_cursor import verify_compiled_object_cursors
        from adventure_studio.scumm_screen_overlay import _chunk

        def symbol(name, kind, rid):
            raw = name.encode("ascii")
            return b"E" + bytes([len(raw)]) + raw + pack("<BBHH", kind, 0, rid, 0xffff)

        def compiled(size, target_frame="IM01"):
            gsym = _chunk("GSYM", symbol("Control", 2, 1))
            rsym = _chunk("RSYM", pack("<H", 1) + symbol("Tool", 9, 2) + symbol("Other", 9, 3))
            return _chunk("room", b"\x06" + _chunk("STAB", gsym + rsym) +
                          _chunk("obim", _chunk("imhd", pack("<H", 2)) +
                                 _chunk(target_frame, _chunk("SMAP", bytes(size - 16)))) +
                          _chunk("obim", _chunk("imhd", pack("<H", 3)) +
                                 _chunk("IM01", _chunk("SMAP", bytes(16385 - 16)))))

        verify_compiled_object_cursors(compiled(16384), "Control", {"Tool"})
        with self.assertRaisesRegex(ValueError, "codierte Objektbild"):
            verify_compiled_object_cursors(compiled(16385), "Control", {"Tool"})
        with self.assertRaisesRegex(ValueError, "fehlt"):
            verify_compiled_object_cursors(compiled(16384, "IM02"), "Control", {"Tool"})
