"""Use the native draw barrier without replacing waits for movement."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import WaitActorDrawIdleStep, WaitActorStep, game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, WAIT_ACTOR_REDRAW_KIND, WAIT_ACTOR_DRAW_IDLE_KIND, append_sequence_step, edit_room_cue_action,
    save_room_cue, sequence_step_fields, set_sequence_skippable,
)

PANEL = ("Service", "StatusPanel", "Close")
ROBOT = "SpeakerRobot"


class ActorRedrawWaitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_roundtrip_keeps_wait_meanings_in_interaction_and_room_cue(self):
        raw = append_sequence_step(self.raw, *PANEL, "Auf Actor warten", ROBOT, None, None, None)
        raw = append_sequence_step(raw, *PANEL, WAIT_ACTOR_REDRAW_KIND, ROBOT, None, None, None)
        raw, cue = save_room_cue(raw, PANEL[0], None, "Bild aktualisieren")
        raw = edit_room_cue_action(raw, PANEL[0], cue, "steps", "append", kind=WAIT_ACTOR_REDRAW_KIND,
                                   target_id=ROBOT)
        raw = append_sequence_step(raw, *PANEL, ROOM_CUE_START, None, None, cue, None)
        story, raw = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertEqual(sequence_step_fields(raw, "|".join(PANEL), 1)[:2], (WAIT_ACTOR_REDRAW_KIND, ROBOT))
        self.assertNotIn('"event": "movement"', raw)
        doc = parse_document(raw)
        self.assertEqual(doc.room_cues[-1].steps, (WaitActorStep(ROBOT, "redraw"),))
        room = next(room for room in doc.rooms if room.name == PANEL[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             doc.sound_assets, inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertEqual(source.count(f"waitForActor({ROBOT});"), 1)
        barrier = rf"getActorRoom\({ROBOT}\) == VAR_ROOM && getActorCostume\({ROBOT}\) != 0\) \{{\s+breakScript\(\);"
        self.assertEqual(len(re.findall(barrier, source)), 2)
        self.assertNotIn(f"waitForAnimation({ROBOT});", source)

    def test_invalid_values_rejected(self):
        with self.assertRaisesRegex(ValueError, "Actor in the sequence room"):
            append_sequence_step(self.raw, *PANEL, WAIT_ACTOR_REDRAW_KIND, "Missing", None, None, None)
        with self.assertRaisesRegex(ValueError, "Bildaktualisierung"):
            WaitActorStep(ROBOT, "unknown")

    def test_draw_status_roundtrip_owns_private_workers_and_distinct_deadlines(self):
        raw = append_sequence_step(self.raw, *PANEL, WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, "var:DrawReady", 24)
        raw = append_sequence_step(raw, *PANEL, WAIT_ACTOR_REDRAW_KIND, ROBOT, None, None, None)
        raw = append_sequence_step(raw, *PANEL, WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, "var:DrawAgain", 7)
        story, reloaded = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertEqual(sequence_step_fields(reloaded, "|".join(PANEL), 0)[:5],
                         (WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, "var:DrawReady", 24))
        self.assertEqual(sequence_step_fields(reloaded, "|".join(PANEL), 2)[:5],
                         (WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, "var:DrawAgain", 7))
        doc = parse_document(reloaded)
        self.assertTrue({"DrawReady", "DrawAgain"}.issubset(game_variable_names(doc)))
        room = next(room for room in doc.rooms if room.name == PANEL[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             doc.sound_assets, inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertEqual(source.count(f"waitForAnimation({ROBOT});"), 2)
        for i, name, limit in ((0, "DrawReady", 24), (1, "DrawAgain", 7)):
            with self.subTest(wait=i):
                self.assertIn(f"local script ASDrawWorker{i}()", source)
                self.assertIn(f"local script ASDrawWatch{i}()", source)
                self.assertIn(f"ASDrawRemaining = {limit};", source)
                self.assertIn(f"if (isScriptRunning(ASDrawWorker{i})) stopScript(ASDrawWorker{i});", source)
                self.assertIn(f"while (isScriptRunning(ASDrawWatch{i})) breakScript();", source)
                self.assertIn(f"ASGameVar_{name} = 0;", source)
                self.assertIn(f"ASGameVar_{name} = 1;", source)

    def test_draw_status_rejects_missing_figure_bad_budget_and_escape(self):
        with self.assertRaisesRegex(ValueError, "Figur im gewählten Raum"):
            append_sequence_step(self.raw, *PANEL, WAIT_ACTOR_DRAW_IDLE_KIND, "Missing", None, "var:DrawReady", 24)
        for budget in (0, 121, True, 2.5):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                WaitActorDrawIdleStep(ROBOT, budget, "DrawReady")
        with self.assertRaises(ValueError):
            WaitActorDrawIdleStep(ROBOT, 24, "no spaces")
        with self.assertRaisesRegex(ValueError, "Ziel-Spielwert"):
            append_sequence_step(self.raw, *PANEL, WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, None, 24)
        raw = append_sequence_step(self.raw, *PANEL, WAIT_ACTOR_DRAW_IDLE_KIND, ROBOT, None, "var:DrawReady", 24)
        with self.assertRaisesRegex(ValueError, "nicht überspringbare"):
            set_sequence_skippable(raw, "|".join(PANEL), True)
