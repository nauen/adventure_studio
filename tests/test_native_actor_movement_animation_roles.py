"""A named COST animation can drive a figure's later walking or standing."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_native_object_script_running import source_fixture


def bind(raw, kind, animation, actor="SpeakerPilot", room="Airlock", hotspot="HatchPanel", verb="LookAt"):
    return append_sequence_step(raw, room, hotspot, verb, kind, actor, animation, None, None)


class NativeMovementAnimationRolesTest(unittest.TestCase):
    def test_following_movement_uses_selected_named_tracks_in_the_existing_costume(self):
        story, raw = source_fixture()
        raw = bind(raw, "Laufanimation der Figur setzen", "gesture")
        raw = bind(raw, "Ruheanimation der Figur setzen", "walk")
        _, native = parse_studio_project(canonical_studio_project(story, raw))
        fields = [sequence_step_fields(native, "Airlock|HatchPanel|LookAt", i)[:3] for i in range(2)]
        self.assertEqual(fields, [
            ("Laufanimation der Figur setzen", "SpeakerPilot", "gesture"),
            ("Ruheanimation der Figur setzen", "SpeakerPilot", "walk"),
        ])
        document = parse_document(native)
        room = next(room for room in document.rooms if room.name == "Airlock")
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                document.interaction_sequences, document.actors,
                                                document.costumes, room, document.sound_assets,
                                                inventory_rooms=document.rooms)
        self.assertIn("getActorCostume(SpeakerPilot) == ResRoom::StationPilotCostumeCost", emitted)
        self.assertIn("setActorWalkFrame(24);", emitted)
        self.assertIn("setActorStandFrame(8);", emitted)

    def test_role_guards_register_only_the_referenced_costume_for_room_compilation(self):
        from adventure_studio.scumm_toolchain import _runtime_costumes

        _, raw = source_fixture()
        base = _runtime_costumes(parse_document(raw))
        self.assertNotIn("StationPilotCostume", base)
        edited = bind(raw, "Laufanimation der Figur setzen", "gesture")
        self.assertEqual(_runtime_costumes(parse_document(edited)), base | {"StationPilotCostume"})

    def test_invalid_animation_is_not_silently_substituted(self):
        _, raw = source_fixture()
        with self.assertRaisesRegex(ValueError, "Animation"):
            bind(raw, "Laufanimation der Figur setzen", "missing_animation")


if __name__ == "__main__":
    unittest.main()
