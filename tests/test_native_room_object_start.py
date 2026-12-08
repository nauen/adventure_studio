"""Contract for triggering a second authored object action without restarting it."""
from types import SimpleNamespace
import unittest

from adventure_studio.scumm_room_object_start import (
    StartRoomObjectStep, room_object_start_choices, room_object_start_source,
    validate_room_object_start,
)


def sequence(room, obj, verb, *, generated=False):
    return SimpleNamespace(room=room, hotspot_id=obj, verb=verb, story_generated=generated)


class RoomObjectStartTest(unittest.TestCase):
    def setUp(self):
        self.items = (
            SimpleNamespace(id="Panel", label="Kontrollpult"),
            SimpleNamespace(id="Machine", label="Generator"),
        )
        self.seqs = (
            sequence("Service", "Panel", "Pull"),
            sequence("Service", "Machine", "Open"),
            sequence("Service", "Machine", "Open"),
            sequence("Service", "Machine", "Close"),
            sequence("Service", "Machine", "Use"),
            sequence("Service", "Machine", "WalkTo", generated=True),
            sequence("Other", "Door", "Open"),
        )

    def test_existing_actions_contribute_one_choice_each_and_keep_room_scope(self):
        self.assertEqual(room_object_start_choices("Service", self.items, self.seqs, "Panel"),
                         (("Generator: Öffnen", "Machine:Open"),
                          ("Generator: Schließen", "Machine:Close")))
        self.assertEqual(room_object_start_choices("Other", self.items, self.seqs, "Panel"), ())

    def test_validates_exact_authored_action_and_rejects_self_and_foreign(self):
        step = StartRoomObjectStep("Machine", "Open")
        validate_room_object_start(step, "Service", "Panel", self.items, self.seqs)
        for obj, verb in (("Machine", "Push"), ("Panel", "Pull"), ("Door", "Open")):
            with self.subTest(obj=obj, verb=verb), self.assertRaises(ValueError):
                validate_room_object_start(StartRoomObjectStep(obj, verb),
                                           "Service", "Panel", self.items, self.seqs)

    def test_native_dispatch_skips_busy_unavailable_and_moved_target(self):
        source = room_object_start_source(StartRoomObjectStep("Machine", "Open"), "  ")
        self.assertEqual(source, (
            "  if (getObjectOwner(Machine) == 15 && !isRoomScriptRunning(Machine)\n"
            "      && getObjectVerbEntrypoint(Machine,Open)) {\n"
            "      startObject(2,Machine,Open,[ Open, Machine, 0 ]);\n"
            "  }\n"
        ))
        self.assertNotIn("doSentence", source)

    def test_real_studio_project_roundtrip_and_native_export(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from adventure_studio.scumm_room_object_start import START_ROOM_OBJECT_KIND
        from test_native_object_script_running import source_fixture

        story, raw = source_fixture()
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", START_ROOM_OBJECT_KIND,
                                   None, None, "AlarmPanel:Pull", None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, "Service|StatusPanel|Open", 0)
        self.assertEqual((fields[0], fields[3]), (START_ROOM_OBJECT_KIND, "AlarmPanel:Pull"))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        compiled = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                doc.interaction_sequences, doc.actors, doc.costumes,
                                                room, doc.sound_assets, inventory_rooms=doc.rooms)
        self.assertIn("getObjectVerbEntrypoint(AlarmPanel,Pull)", compiled)
        self.assertIn("startObject(2,AlarmPanel,Pull,[ Pull, AlarmPanel, 0 ]);", compiled)
        self.assertIn("delaySeconds(4)", compiled)

    def test_context_bound_verbs_and_unknown_symbols_are_not_executable_inputs(self):
        for obj, verb in (("Machine", "Use"), ("Machine", "TalkTo"),
                          ("Machine", "WalkTo"), ("Machine", "walk"),
                          ("Room::Machine", "Open"), ("Machine;stop()", "Open")):
            with self.subTest(obj=obj, verb=verb), self.assertRaises(ValueError):
                StartRoomObjectStep(obj, verb)


if __name__ == "__main__":
    unittest.main()
