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

    def test_restart_executes_once_after_the_skip_scope_and_controls_close(self):
        from adventure_studio.studio_sequences import set_sequence_scene_input, set_sequence_skippable
        raw = self.append(self.raw, "Warten", 2)
        raw = self.append(raw, RESTART)
        key = "|".join(DOOR)
        raw = set_sequence_scene_input(raw, key, True, True, ("PlayMenu", key, False, False, False),
                                       pause_background=True)
        raw = set_sequence_skippable(raw, key, True)
        verb = self.source(raw).split("case Pull:", 1)[1]
        self.assertEqual(verb.count("restartGame();"), 1)
        self.assertLess(verb.index("                }\n            }\n", verb.index("try {")), verb.index("softCursorOn();"))
        self.assertLess(verb.index("softCursorOn();"), verb.index("restartGame();"))
        self.assertLess(verb.index("softUserPutOn();"), verb.index("restartGame();"))

    def test_restart_without_a_wait_has_no_empty_cutscene(self):
        from adventure_studio.studio_sequences import set_sequence_skippable
        raw = set_sequence_skippable(self.append(self.raw, RESTART), "|".join(DOOR), True)
        verb = self.source(raw).split("case Pull:", 1)[1]
        self.assertEqual(verb.count("restartGame();"), 1)
        self.assertNotIn("cutscene(", verb)

    def test_play_menu_choices_are_available_without_unused_operands(self):
        from importlib.util import find_spec
        if not find_spec("gradio"):
            self.skipTest("Studio dependencies unavailable")
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        kind = next(component for component in app.blocks.values()
                    if getattr(component, "elem_id", None) == "native-action-kind")
        choices = {value for _, value in kind.choices}
        self.assertTrue({PAUSE, RESTART} <= choices)
        fields = next(binding.fn for binding in app.fns.values()
                      if getattr(binding.fn, "__name__", "") == "native_action_labels")
        for choice in (PAUSE, RESTART):
            self.assertTrue(all(update.get("visible") is False for update in fields(choice)))
