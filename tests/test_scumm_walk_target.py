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
