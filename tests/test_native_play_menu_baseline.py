"""Small first-use contracts for author-controlled stock SCUMM v6 game actions."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields

DOOR = ("Harbor", "Door", "Pull")
PAUSE = "Spiel pausieren"
RESTART = "Neues Spiel starten"


class NativePlayMenuBaseline(TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("PlayMenu", (scrolling_fixture(), destination_fixture())))

    def append(self, raw, label, amount=None):
        return append_sequence_step(raw, *DOOR, label, None, None, None, amount)

    def source(self, raw):
        document = parse_document(raw)
        room = document.rooms[0]
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms)

    def test_native_pause_is_an_operand_free_action_and_preserves_following_steps(self):
        raw = self.append(self.raw, PAUSE)
        raw = self.append(raw, "Warten", 1)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, "|".join(DOOR), 0)[:5],
                         (PAUSE, None, None, None, None))
        verb = self.source(raw).split("case Pull:", 1)[1]
        self.assertEqual(verb.count("pauseGame();"), 1)
        self.assertLess(verb.index("pauseGame();"), verb.index("delaySeconds(1);"))

    def test_explicit_new_game_is_a_terminal_native_action(self):
        raw = self.append(self.raw, RESTART)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, "|".join(DOOR), 0)[:5],
                         (RESTART, None, None, None, None))
        self.assertEqual(self.source(raw).split("case Pull:", 1)[1].count("restartGame();"), 1)
        with self.assertRaisesRegex(ValueError, "final|letzte|Schluss"):
            self.append(raw, "Warten", 1)
