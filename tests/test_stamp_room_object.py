"""Check the real native strip coordinates and the no-move argument."""
from unittest import TestCase

from adventure_studio.scumm_stamp_room_object import StampRoomObjectStep


class StampRoomObjectTest(TestCase):
    def test_native_strip_coordinates_and_actual_state(self):
        step = StampRoomObjectStep("Panel", 2, (80, 56))
        self.assertEqual(step.scummc(), "stampObject(Panel,10,7,2);")
        self.assertEqual(step.rendered_state, 2)

    def test_no_move_keeps_native_default_image(self):
        step = StampRoomObjectStep("Panel", 0)
        self.assertEqual(step.scummc(), "stampObject(Panel,-1,0,0);")
        self.assertEqual(step.rendered_state, 1)

    def test_no_rounding_or_out_of_range_operands(self):
        for point in ((78, 56), (-8, 24), (32768, 0), (False, 56), (80,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                StampRoomObjectStep("Panel", 2, point)
        with self.assertRaises(ValueError):
            StampRoomObjectStep("Panel", 256)

    def test_normal_authoring_round_trips_native_position_and_existing_state(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.scumm_stamp_room_object import STAMP_ROOM_OBJECT
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from station_live_state_notice_scenario import seed

        story, raw = seed()
        raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Open", STAMP_ROOM_OBJECT,
                                   None, None, "WindowPanel", 2, 80, 56)
        raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Close", STAMP_ROOM_OBJECT,
                                   None, None, "WindowPanel", 0)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, "Airlock|WindowPanel|Open", 0)
        self.assertEqual(fields[3:7], ("WindowPanel", 2, 80, 56))
        self.assertEqual(sequence_step_fields(reopened, "Airlock|WindowPanel|Close", 0)[3:7],
                         ("WindowPanel", 0, None, None))
        document = parse_document(reopened)
        room = next(item for item in document.rooms if item.name == "Airlock")
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name, document.interaction_sequences,
                                               document.actors, document.costumes, room,
                                               inventory_rooms=document.rooms)
        self.assertIn("setObjectState(WindowPanel,0);\n            stampObject(WindowPanel,10,7,2);", emitted)
        self.assertIn("stampObject(WindowPanel,-1,0,0);", emitted)
        with self.assertRaisesRegex(ValueError, "gewählte Bild"):
            append_sequence_step(reopened, "Airlock", "WindowPanel", "Open", STAMP_ROOM_OBJECT,
                                 None, None, "WindowPanel", 40)
        with self.assertRaisesRegex(ValueError, "vollständig"):
            append_sequence_step(reopened, "Airlock", "WindowPanel", "Open", STAMP_ROOM_OBJECT,
                                 None, None, "WindowPanel", 2, 640, 56)
