from unittest import TestCase

from adventure_studio.scumm_walk_target import (
    WalkActorTargetStep, validate_walk_actor_target, walk_actor_target_source,
)


class NamedWalkTargetContractTest(TestCase):
    def setUp(self):
        self.actors = {"SpeakerTechnician", "SpeakerRobot"}
        self.objects = {"StatusPanel", "Door2"}

    def test_room_object_keeps_its_own_native_walk_point(self):
        step = WalkActorTargetStep("SpeakerTechnician", "object", "Door2")
        validate_walk_actor_target(step, self.actors, self.objects)
        self.assertIn("walkActorToObj(SpeakerTechnician, Door2, 0);", walk_actor_target_source(step))

    def test_actor_is_resolved_during_play_and_all_direct_signed_offsets_are_preserved(self):
        for offset in (-32768, -24, 0, 24, 32767):
            step = WalkActorTargetStep("SpeakerTechnician", "actor", "SpeakerRobot", offset)
            validate_walk_actor_target(step, self.actors, self.objects)
            source = walk_actor_target_source(step)
            self.assertIn("getActorRoom(SpeakerTechnician) == VAR_ROOM", source)
            self.assertIn(f"walkActorToObj(SpeakerTechnician, SpeakerRobot, {offset});", source)

    def test_rejects_wrong_room_wrong_kind_and_object_only_offset(self):
        for kind, target, offset in (("actor", "SpeakerPilot", 1), ("actor", "SpeakerTechnician", 1),
                                     ("object", "SpeakerRobot", 0), ("object", "Door2", 7),
                                     ("actor", "SpeakerRobot", True), ("actor", "SpeakerRobot", 32768)):
            with self.subTest(kind=kind, target=target, offset=offset), self.assertRaises(ValueError):
                validate_walk_actor_target(WalkActorTargetStep("SpeakerTechnician", kind, target, offset),
                                           self.actors, self.objects)

    def test_roundtrip_and_override_keep_named_targets_dynamic(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import (
            ActorAsset, GameDocument, InteractionSequence, WaitActorStep,
            canonical_json, parse_document,
        )
        actors = (ActorAsset("Companion", "NativeGesture", "Harbor", 300, 100),
                  ActorAsset("Guide", "NativeGesture", "Harbor", 400, 100))
        sequence = InteractionSequence("Harbor", "Key", "Close", (
            WalkActorTargetStep("Guide", "object", "Door"),
            WalkActorTargetStep("Companion", "actor", "Guide", 24), WaitActorStep("Guide"),
        ), skippable=True)
        document = GameDocument("Scene", (scrolling_fixture(), destination_fixture()),
                                (gesture_fixture(),), actors, interaction_sequences=(sequence,))
        self.assertEqual(parse_document(canonical_json(document)), document)
        source = ("room Harbor {\n    object Key {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n    object Door {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n    local script entry() {\n    }\n}\n")
        compiled = inject_interaction_sequences(source, "Harbor", (sequence,), actors, document.costumes)
        self.assertIn("object Door;", compiled[:compiled.index("object Key {")])
        normal, skipped = compiled.split("} override {")
        for path in (normal, skipped):
            self.assertIn("walkActorToObj(Guide, Door, 0);", path)
            self.assertIn("walkActorToObj(Companion, Guide, 24);", path)
            self.assertIn("waitForActor(Guide);", path)
            self.assertNotIn("putActorAt(Guide", path)

    def test_escape_does_not_move_target_ahead_of_the_authored_walk(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import (
            ActorAsset, GameDocument, InteractionSequence, MoveActorStep, WaitActorStep,
        )

        actors = (ActorAsset("Companion", "NativeGesture", "Harbor", 200, 100),
                  ActorAsset("Guide", "NativeGesture", "Harbor", 300, 100))
        sequence = InteractionSequence("Harbor", "Key", "Close", (
            MoveActorStep("Guide", 350, 100),
            WalkActorTargetStep("Companion", "actor", "Guide", 24),
            WaitActorStep("Companion"),
            MoveActorStep("Guide", 600, 100),
        ), skippable=True)
        document = GameDocument("Scene", (scrolling_fixture(), destination_fixture()),
                                (gesture_fixture(),), actors, interaction_sequences=(sequence,))
        source = ("room Harbor {\n    object Key {\n"
                  "        verb(int vrb, int objA, int objB) {\n"
                  "        }\n    }\n"
                  "    local script entry() {\n    }\n}\n")
        compiled = inject_interaction_sequences(source, "Harbor", (sequence,), actors, document.costumes)
        normal, skipped = compiled.split("} override {")
        operations = ("putActorAt(Guide, 350, 100", "walkActorToObj(Companion, Guide, 24)",
                      "waitForActor(Companion)", "putActorAt(Guide, 600, 100")
        for path in (normal, skipped):
            positions = [path.index(operation) for operation in operations]
            self.assertEqual(positions, sorted(positions))
        # Interrupting after the walk has sampled Guide's position must
        # resume waiting, not start a second walk after Guide was moved.
        for progress in range(1, 5):
            self.assertIn(f"ASCommittedSteps = {progress};", normal)
            self.assertIn(f"if (ASCommittedSteps < {progress})", skipped)

    def test_normal_editor_contract_saves_and_reopens_both_target_choices(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_costume_probe import gesture_fixture
        from adventure_studio.scumm_project import ActorAsset, GameDocument, canonical_json, parse_document
        from adventure_studio.scumm_walk_target import WALK_TO_ACTOR_KIND, WALK_TO_OBJECT_KIND
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields

        actors = (ActorAsset("Companion", "NativeGesture", "Harbor", 300, 100),
                  ActorAsset("Guide", "NativeGesture", "Harbor", 400, 100))
        doc = GameDocument("Scene", (scrolling_fixture(), destination_fixture()), (gesture_fixture(),), actors)
        raw = canonical_json(doc)
        for kind, target, amount in ((WALK_TO_OBJECT_KIND, "Door", None),
                                     (WALK_TO_ACTOR_KIND, "Companion", -24)):
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                       "Guide", None, target, amount)
        project = parse_document(raw)
        self.assertEqual(project.interaction_sequences[0].steps, (
            WalkActorTargetStep("Guide", "object", "Door"),
            WalkActorTargetStep("Guide", "actor", "Companion", -24),
        ))
        for index, kind, target, amount in ((0, WALK_TO_OBJECT_KIND, "Door", 0),
                                            (1, WALK_TO_ACTOR_KIND, "Companion", -24)):
            fields = sequence_step_fields(raw, "Harbor|Key|Close", index)
            self.assertEqual(fields[:5], (kind, "Guide", None, target, amount))
