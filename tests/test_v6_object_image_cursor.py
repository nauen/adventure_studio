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
