import unittest

from adventure_studio.scumm_actor_scale import ActorScaleStep, actor_scale_operations


class ActorScaleTest(unittest.TestCase):
    def test_explicit_automatic_mode_never_uses_an_integer_sentinel(self):
        self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", None)),
                         ("setActorFollowBoxes();",))
        self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", 0)),
                         ("setActorIgnoreBoxes();", "setActorScale(0);"))

    def test_manual_uses_native_uniform_scale_after_disabling_walkbox_scaling(self):
        for size in (1, 140, 255):
            with self.subTest(size=size):
                self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", size)),
                                 ("setActorIgnoreBoxes();", f"setActorScale({size});"))

    def test_invalid_engine_operand_is_not_silently_truncated(self):
        for size in (-1, 256, False, 140.0, "140"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                ActorScaleStep("SpeakerHarborMaster", size)
        with self.assertRaises(ValueError):
            ActorScaleStep("", 140)


class ActorScaleAuthoringTest(unittest.TestCase):
    def test_authoring_round_trip_and_skip_preserve_final_box_and_clipping_order(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import ActorAsset, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            append_sequence_step, append_selected_sequence_step, set_sequence_skippable,
            sequence_step_fields,
        )
        from test_palette_demo import PaletteDemoTests

        game = PaletteDemoTests.game()
        room = game.rooms[0]
        costume = gesture_fixture()
        actor = ActorAsset("Guard", costume.name, room.name, 50, 80, "E")
        project = replace(game, costumes=(costume,), actors=(actor,))
        empty = canonical_json(project)
        identity = f"{room.name}|Door|Pull"
        edited = append_sequence_step(empty, room.name, "Door", "Pull", "Actor Größe festlegen",
                                      actor.id, None, None, 117)
        for kind, amount in (("Warten", 3), ("Actor Walkbox-Perspektive", None),
                             ("Actor Z-Clipping", 0)):
            edited = append_selected_sequence_step(edited, identity, kind,
                                                   actor.id, None, None, amount)
        edited = set_sequence_skippable(edited, identity, True)
        reopened = parse_document(edited)
        self.assertEqual(parse_document(canonical_json(reopened)), reopened)
        actions = reopened.interaction_sequences[0].steps
        self.assertEqual((actions[0], actions[2]),
                         (ActorScaleStep(actor.id, 117), ActorScaleStep(actor.id, None)))
        self.assertEqual(sequence_step_fields(edited, identity, 0)[:5],
                         ("Actor Größe festlegen", actor.id, None, None, 117))
        self.assertEqual(sequence_step_fields(edited, identity, 2)[:2],
                         ("Actor Walkbox-Perspektive", actor.id))

        compiled = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                reopened.interaction_sequences, reopened.actors,
                                                reopened.costumes, room)
        normal, marker, skip = compiled.partition("} override {")
        self.assertTrue(marker)
        self.assertLess(normal.index("setActorIgnoreBoxes();"), normal.index("setActorScale(117);"))
        self.assertLess(normal.index("setActorScale(117);"), normal.index("delaySeconds(3);"))
        self.assertNotIn("setActorScale(117);", skip)
        self.assertLess(skip.index("setActorFollowBoxes();"), skip.index("setActorZClip(0);"))
        self.assertIn("getActorRoom(Guard) == VAR_ROOM", skip)

        # A mode switch after a clip resets the force-clip, including after Escape.
        reset_last = replace(reopened.interaction_sequences[0], steps=(*actions[:2], actions[3], actions[2]))
        compiled = inject_interaction_sequences(scummc_room_source(room), room.name, (reset_last,),
                                                reopened.actors, reopened.costumes, room)
        self.assertNotIn("setActorZClip(0);", compiled.partition("} override {")[2])
