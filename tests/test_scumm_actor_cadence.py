import unittest

from adventure_studio.scumm_actor_cadence import ActorAnimationCadenceStep


class ActorAnimationCadenceTest(unittest.TestCase):
    def test_native_ticks_are_not_seconds_and_zero_is_not_a_pause_sentinel(self):
        for ticks in (0, 1, 24, 255):
            with self.subTest(ticks=ticks):
                self.assertEqual(ActorAnimationCadenceStep("SpeakerPilot", ticks).operation(),
                                 f"setActorAnimSpeed({ticks});")

    def test_invalid_operands_are_not_silently_truncated_or_retargeted(self):
        for ticks in (-1, 256, 1.5, False, "4", None):
            with self.subTest(ticks=ticks), self.assertRaises(ValueError):
                ActorAnimationCadenceStep("SpeakerPilot", ticks)
        with self.assertRaises(ValueError):
            ActorAnimationCadenceStep("", 4)


class ActorPacingAuthoringTest(unittest.TestCase):
    def test_walk_and_animation_timing_round_trip_independently_on_escape(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import ActorAsset, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            append_sequence_step, append_selected_sequence_step, sequence_step_fields,
            set_sequence_skippable,
        )
        from test_palette_demo import PaletteDemoTests

        game = PaletteDemoTests.game()
        room = game.rooms[0]
        costume = gesture_fixture()
        name = "Guard"
        actor = ActorAsset(name, costume.name, room.name, 50, 80, "E")
        initial = canonical_json(replace(game, costumes=(costume,), actors=(actor,)))
        key = f"{room.name}|Door|Pull"
        edited = append_sequence_step(initial, room.name, "Door", "Pull", "Actor Lauftempo",
                                      name, None, None, None, x=3, y=2)
        for kind, amount, x, y in (("Actor Animationsrhythmus", 8, None, None),
                                    ("Actor laufen lassen", None, 130, 80),
                                    ("Auf Actor warten", None, None, None),
                                    ("Actor Lauftempo", None, 8, 2),
                                    ("Actor Animationsrhythmus", 0, None, None),
                                    ("Actor drehen", None, None, None)):
            edited = append_selected_sequence_step(edited, key, kind, name, None, None, amount, x=x, y=y,
                                                   direction="E" if kind=="Actor drehen" else None)
        reopened = parse_document(set_sequence_skippable(edited, key, True))
        self.assertEqual(parse_document(canonical_json(reopened)), reopened)
        self.assertEqual(sequence_step_fields(edited, key, 0)[:7],
                         ("Actor Lauftempo", name, None, None, 1, 3, 2))
        self.assertEqual(sequence_step_fields(edited, key, 1)[:5],
                         ("Actor Animationsrhythmus", name, None, None, 8))
        script = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             reopened.interaction_sequences, reopened.actors,
                                             reopened.costumes, room)
        normal, marker, skip = script.partition("} override {")
        self.assertTrue(marker)
        self.assertLess(normal.index("setActorWalkSpeed(3,2);"), normal.index("walkActorTo(Guard, 130, 80);"))
        self.assertLess(normal.index("setActorAnimSpeed(8);"), normal.index("walkActorTo(Guard, 130, 80);"))
        self.assertIn("setActorAnimSpeed(0);", skip)
        self.assertIn("setActorWalkSpeed(8,2);", skip)
        self.assertNotIn("setActorWalkSpeed(3,2);", skip)
        self.assertNotIn("setActorAnimSpeed(8);", skip)
        self.assertLess(skip.index("putActorAt(Guard, 130, 80,"),skip.index("setActorWalkSpeed(8,2);"))
        self.assertLess(skip.index("setActorWalkSpeed(8,2);"),skip.index("setActorDirection(90);"))
        self.assertIn("getActorRoom(Guard) == VAR_ROOM", skip)
