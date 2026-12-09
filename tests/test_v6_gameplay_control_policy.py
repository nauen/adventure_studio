"""Contract: persistent independent gameplay control actions, not per-scene flags."""
from unittest import TestCase

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, save_room_cue, sequence_step_fields, sequence_steps,
)
from test_global_puzzle_routine import authored_diagnosis


class V6GameplayControlPolicy(TestCase):
    def test_normal_actions_remain_independent_after_reopening(self):
        story, raw, _ = authored_diagnosis()
        key = "Service|StatusPanel|Open"
        kinds = ("Spieleingabe sperren", "Spieleingabe sperren", "Mauszeiger einblenden")
        for kind in kinds:
            raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", kind, None, None, None, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(tuple(sequence_step_fields(reopened, key, i)[0] for i in range(len(kinds))), kinds)

    def test_game_driven_release_does_not_require_a_player_click(self):
        story, raw, _ = authored_diagnosis()
        title = "Bedienung wieder freigeben"
        raw, cue = save_room_cue(raw, "Service", None, title, scope="game")
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Warten", amount=2)
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Spieleingabe freigeben")
        for kind, target in (("Spieleingabe sperren", None), ("Hintergrundablauf starten", cue)):
            raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", kind, None, None, target, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_steps(reopened, "Service|StatusPanel|Open"),
                         ("Spieleingabe sperren", f"Hintergrundablauf starten: {title}"))
        model = parse_document(reopened)
        release, = (item for item in model.room_cues if item.id == cue)
        self.assertEqual(release.scope, "game")
        self.assertEqual(len(release.steps), 2)
        self.assertEqual(reopened, raw)
