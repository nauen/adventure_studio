from unittest import TestCase

from adventure_studio.scumm_room_shadow import RoomShadowStep


class RoomShadowTest(TestCase):
    def test_whole_room_uses_native_rgb_first(self):
        self.assertEqual(RoomShadowStep(128, 96, 256, 3, 10).scummc(),
                         "setRoomShadow(128,96,256,3,10);")

    def test_shift_orders_ranges_as_the_classic_kernel_expects(self):
        self.assertEqual(RoomShadowStep(128, 96, 256, 3, 10, (228, 255)).scummc(),
                         "shiftShadowPalette(3,10,128,96,256,228,256);")

    def test_guards_native_palette_ranges(self):
        for first, last, source in ((-1, 200, None), (6, 5, None), (0, 256, None),
                                    (3, 8, (32, 30)), (3, 8, (250, 256)), (True, 8, None)):
            with self.subTest(first=first,last=last,source=source), self.assertRaises(ValueError):
                RoomShadowStep(128, 96, 256, first, last, source)

    def test_selects_an_actor_without_switching_the_global_palette(self):
        from adventure_studio.scumm_room_shadow import ActorShadowStep

        self.assertEqual(ActorShadowStep("Hero", True).scummc(),
                         ("setCurrentActor(Hero);", "setActorShadowMode(32);"))
        self.assertEqual(ActorShadowStep("Hero", False).scummc()[1], "setActorShadowMode(0);")
        with self.assertRaises(ValueError):
            ActorShadowStep("Room::Hero", True)

    def test_normal_authoring_round_trips_and_emits_the_classic_engine_calls(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.scumm_room_shadow import ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ROOM_SHADOW_KIND
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from station_live_state_notice_scenario import ROOM, PANEL, seed

        story, raw = seed()
        doc = parse_document(raw)
        actor = next(a.id for a in doc.actors if a.room == ROOM)
        room = next(item for item in doc.rooms if item.name == ROOM)
        last_color = len(room.palette) - 1
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_SHADOW_KIND,
                                   None, None, None, None, 0, last_color, "S", "128, 128, 128")
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_SHADOW_ON_KIND, actor, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", ACTOR_SHADOW_OFF_KIND, actor, None, None, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 1)
        self.assertEqual((fields[0], fields[5], fields[6], fields[8]),
                         (ROOM_SHADOW_KIND, 0, last_color, "128, 128, 128"))
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 2)[:2],
                         (ACTOR_SHADOW_ON_KIND, actor))
        doc = parse_document(reopened)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"setRoomShadow(128,128,128,0,{last_color});", emitted)
        self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", emitted)
        self.assertIn("setActorShadowMode(32);", emitted)
        self.assertIn("setActorShadowMode(0);", emitted)
        self.assertIn("setCurrentActor(VAR_EGO);", emitted)
