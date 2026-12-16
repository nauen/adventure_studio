"""One puzzle interaction can remember the value of the currently chosen slot."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, remove_state_list, save_state_list, sequence_step_fields, set_sequence_skippable,
)


class GameValueTransferTest(unittest.TestCase):
    def test_remember_selected_archive_value_and_keep_it_if_the_selector_is_invalid(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, key = save_state_list(raw, None, "Archivfächer", [3, 11, -7, 45])
        raw = append_sequence_step(raw, "Office", "Photo", "Open", "Spielvariable setzen",
                                   None, None, "var:Archivfach", 2)
        raw = append_sequence_step(raw, "Office", "Photo", "Pull", "Wert übernehmen",
                                   f"var:cellvar:{key}:Archivfach", None, "var:Gemerkt", None)
        raw = set_sequence_skippable(raw, "Office|Photo|Pull", True)
        saved_story, native = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, saved_story)
        document = parse_document(native)
        self.assertEqual(sequence_step_fields(native, "Office|Photo|Pull", 0)[:4],
                         ("Wert übernehmen", f"var:cellvar:{key}:Archivfach", None, "var:Gemerkt"))
        with self.assertRaisesRegex(ValueError, "Werteliste"):
            remove_state_list(native, key)
        office = next(room for room in document.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(office), office.name, document.interaction_sequences,
                                              document.actors, document.costumes, office, document.sound_assets,
                                              inventory_rooms=document.rooms, state_lists=document.state_lists)
        index = "ASGameVar_Archivfach"
        store = f"ASGameVar_Gemerkt = ASStateList_{key}[{index} - 1];"
        guard = f"if ({index} >= 1 && {index} <= 4) {{ {store} }}"
        self.assertEqual(source.count(store), 2)
        self.assertEqual(source.count(guard), 2)
        self.assertIn("if (ASCommittedSteps < 1)", source)
