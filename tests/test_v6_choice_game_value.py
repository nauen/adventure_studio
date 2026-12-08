"""One authored selection safely maps a puzzle position to its assigned value."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_professor import EXAMPLE, author_project


LABEL = "Wert anhand einer Auswahl setzen"


class ChoiceGameValueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def step(self, raw, verb="Pull", fallback=None, values="41\n7\n83"):
        return append_sequence_step(raw, "Office", "Photo", verb, LABEL,
                                    "var:Archivfach", None, "var:Code", fallback, subtitle=values)

    def test_roundtrip_guard_and_ordered_escape_use_native_selection(self):
        raw = append_sequence_step(self.native, "Office", "Photo", "Pull", "Spielvariable setzen",
                                   None, None, "var:Archivfach", 2)
        raw = self.step(raw)
        raw = self.step(raw, verb="Open", fallback=-9)
        raw = set_sequence_skippable(raw, "Office|Photo|Pull", True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        fields = sequence_step_fields(reopened, "Office|Photo|Open", 0)
        self.assertEqual(fields[:5], (LABEL, "var:Archivfach", None, "var:Code", -9))
        self.assertEqual(fields[8], "41\n7\n83")
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, room, doc.sound_assets,
                                              inventory_rooms=doc.rooms, state_lists=doc.state_lists)
        index = "ASGameVar_Archivfach"
        store = f"ASGameVar_Code = pickOneOf({index} - 1, [41,7,83]);"
        guard = f"if ({index} >= 1 && {index} <= 3) {{ {store} }}"
        self.assertEqual(source.count(guard), 2)
        self.assertIn(f"ASGameVar_Code = pickOneOfDefault({index} - 1, [41,7,83], -9);", source)
        self.assertIn("if (ASCommittedSteps < 2)", source)

    def test_accepts_the_native_capacity_and_rejects_bad_values(self):
        text = "\n".join(map(str, range(1, 101)))
        raw = self.step(self.native, values=text)
        self.assertEqual(sequence_step_fields(raw, "Office|Photo|Pull", 0)[8], text)
        for values in ("", "41\nvier", "32768", text + "\n101"):
            with self.subTest(values=values[-10:]), self.assertRaisesRegex(ValueError, "Werte"):
                self.step(self.native, values=values)
