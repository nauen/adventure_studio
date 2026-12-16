"""Normal interactions can branch on the actual controlled character."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_condition_form,
    sequence_choices, set_sequence_condition,
)
from check_v6_player_switch import seed


class ActivePlayerConditionTest(TestCase):
    @classmethod
    def setUpClass(cls):
        _, raw = seed()
        cls.raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull",
                                       "Objektzustand setzen", None, None, "StatusPanel", 0)

    def test_roundtrip_compiles_two_disjoint_actor_branches(self):
        action = "Service|StatusPanel|Pull"
        hero = "native:active-player:hero:is"
        pilot = "native:active-player:SpeakerPilot:is"
        raw = duplicate_sequence_variant(self.raw, action, hero, None)
        raw = duplicate_sequence_variant(raw, action, pilot, None)
        project = parse_document(raw)
        variants = [identity for label, identity in sequence_choices(raw)
                    if label.startswith("Service / StatusPanel / Pull [wenn")]
        self.assertEqual({sequence_condition_form(project, key)[0] for key in variants},
                         {hero, pilot})
        room = next(room for room in project.rooms if room.name == "Service")
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            project.interaction_sequences, project.actors,
                                            project.costumes, room, inventory_rooms=project.rooms)
        self.assertIn("VAR_EGO == hero", code)
        self.assertIn("VAR_EGO == SpeakerPilot", code)
        self.assertNotIn("ASGameVar_", "\n".join(line for line in code.splitlines() if "VAR_EGO ==" in line))

    def test_invalid_actor_and_overlapping_variants_stay_rejected(self):
        action = "Service|StatusPanel|Pull"
        with self.assertRaisesRegex(ValueError, "Spielfigur"):
            set_sequence_condition(self.raw, action, "native:active-player:Missing:is", None)
        raw = duplicate_sequence_variant(self.raw, action, "native:active-player:hero:is-not", None)
        with self.assertRaises(ValueError):
            duplicate_sequence_variant(raw, action, "native:active-player:SpeakerPilot:is", None)
