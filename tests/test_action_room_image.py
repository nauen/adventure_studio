from unittest import TestCase

from adventure_studio.scumm_action_room_image import RoomActionImageStep, verb_bitmap_position


class RoomActionImageGeometryTest(TestCase):
    def test_draw_and_click_share_the_native_strip(self):
        step = RoomActionImageStep("ASCustomVerb0", "Marker")
        self.assertEqual(step.image_commands(14, 176, 24, 16), (
            "setCurrentVerb(ASCustomVerb0);", "setVerbOff();", "redrawVerb();",
            "setVerbImage(Marker);", "setVerbXY(8,176);",
        ))
        self.assertEqual(verb_bitmap_position(319, 192, 8, 8), (312, 192))

    def test_active_bar_geometry_not_an_arbitrary_import_limit(self):
        self.assertEqual(verb_bitmap_position(10, 168, 48, 32, 164), (8, 168))
        for args in ((319, 192, 16, 8), (10, 192, 16, 16), (10, 145, 16, 8, 152)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "Aktionsleiste"):
                verb_bitmap_position(*args)

    def test_the_source_is_an_existing_local_object_name(self):
        with self.assertRaises(ValueError):
            RoomActionImageStep("ASCustomVerb0", "OtherRoom::Marker")
        with self.assertRaises(ValueError):
            RoomActionImageStep("ASCustomVerb0", None).image_commands(8, 192, 16, 8)

    def test_native_authoring_keeps_project_position_and_availability(self):
        from adventure_studio.scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb, sequence_step_fields
        from station_live_state_notice_scenario import ROOM, PANEL, seed

        story, raw = seed()
        raw, scanner = save_custom_verb(raw, None, "Scan", 124, 180, ord("z"))
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTION_ROOM_IMAGE_KIND,
                                   "Relay", None, "verb:" + scanner, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", RESTORE_ACTION_LABEL_KIND,
                                   None, None, "verb:" + scanner, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 1)[:4],
                         (ACTION_ROOM_IMAGE_KIND, "Relay", None, "verb:" + scanner))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms,
                                               project_verbs=doc.custom_verbs, action_bar_verbs={scanner})
        self.assertIn(f"unless(ASRemovedActionSlot[{scanner}])", emitted)
        self.assertIn("setVerbImage(Relay);", emitted)
        self.assertLess(emitted.index("object Relay;"), emitted.index("setVerbImage(Relay);"))
        self.assertLess(emitted.index("setVerbImage(Relay);"), emitted.index("object Relay {"))
        self.assertEqual(emitted.count("object Relay;"), 1)
        self.assertIn("setVerbXY(120,180);", emitted)
        self.assertIn('setVerbName("Scan");', emitted)
        self.assertIn("setVerbXY(124,180);", emitted)
        self.assertIn(f"ASVerbAvailability[{scanner}]", emitted)
