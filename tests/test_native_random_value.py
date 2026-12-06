"""Both signed draw endpoints and Escape use the same persistent variable."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
KIND = "Spielvariable zufällig setzen"
KEY = f"{ROOM}|{PANEL}|Close"


class NativeRandomValueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_numeric_rng_is_a_real_game_variable_and_escape_cannot_redraw_completed_steps(self):
        raw = append_sequence_step(self.original, ROOM, PANEL, "Close", KIND,
                                   None, None, "var:Chance", -2, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", KIND,
                                   None, None, "var:Other", 0, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Spielvariable ändern",
                                   None, None, "var:Other", 10)
        raw = set_sequence_skippable(raw, KEY, True)
        story, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(self.story, story)
        self.assertEqual(sequence_step_fields(reopened, KEY, 0)[3:6], ("var:Chance", -2, 0))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        normal, skipped = emitted.split("case Close:", 1)[1].split("case ", 1)[0].split("override", 1)
        self.assertRegex(normal, r"ASRandomStepsDone = 0;\s+cutscene")
        self.assertRegex(normal, r"ASGameVar_Chance = getRandomNumberRange\(-2,0\);\s+ASRandomStepsDone = 1;")
        self.assertRegex(normal, r"ASGameVar_Other = getRandomNumber\(2\);\s+ASRandomStepsDone = 2;")
        self.assertRegex(skipped, r"if \(ASRandomStepsDone < 1\) \{\s+ASGameVar_Chance = getRandomNumberRange")
        self.assertRegex(skipped, r"if \(ASRandomStepsDone < 2\) \{\s+ASGameVar_Other = getRandomNumber")
        self.assertRegex(skipped, r"if \(ASRandomStepsDone < 3\) \{\s+ASGameVar_Other = ASGameVar_Other \+ \(10\);")

    def test_fixed_value_and_true_15_bit_width_are_checked(self):
        fixed = append_sequence_step(self.original, ROOM, PANEL, "Close", KIND,
                                     None, None, "var:Chance", -1, -1)
        self.assertEqual(sequence_step_fields(fixed, KEY, 0)[3:6], ("var:Chance", -1, -1))
        for low, high in ((1, 0), (-32768, 0), (0, 32768), (0, .5)):
            with self.assertRaises(ValueError):
                append_sequence_step(self.original, ROOM, PANEL, "Close", KIND,
                                     None, None, "var:Chance", low, high)
