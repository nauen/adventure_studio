"""Closing the existing banner can feed a real named game decision."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.scumm_room_notice import MODAL_TEXT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


class ModalResultTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def source(self, raw):
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == "Service")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, room_cues=doc.room_cues)

    def test_optional_result_reopens_and_is_captured_immediately(self):
        raw = append_sequence_step(self.original, "Service", "StatusPanel", "Close", MODAL_TEXT_KIND,
                                   None, None, "var:Confirmation", None, subtitle="CONFIRM TERMINAL")
        story, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertIn("Confirmation", game_variable_names(parse_document(reopened)))
        self.assertEqual(sequence_step_fields(reopened, "Service|StatusPanel|Close", 0)[3],
                         "var:Confirmation")
        self.assertRegex(self.source(reopened),
                         r'sysPrint[(]"CONFIRM TERMINAL"[)];\n +ASGameVar_Confirmation = VAR_KEYPRESS;')

    def test_old_message_has_no_implicit_response_storage(self):
        raw = append_sequence_step(self.original, "Service", "StatusPanel", "Close", MODAL_TEXT_KIND,
                                   None, None, None, None, subtitle="CONFIRM TERMINAL")
        generated = self.source(raw)
        self.assertIn('sysPrint("CONFIRM TERMINAL");', generated)
        self.assertNotRegex(generated, r"ASGameVar_\w+ = VAR_KEYPRESS;")
