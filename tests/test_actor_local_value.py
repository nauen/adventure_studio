from unittest import TestCase

from adventure_studio.scumm_actor_local_value import ActorLocalValue


class ActorLocalValueTest(TestCase):
    def test_selects_an_actor_without_sharing_another_actors_value(self):
        engineer, robot = ActorLocalValue("Engineer", 1), ActorLocalValue("Robot", 1)
        self.assertEqual(engineer.read(), "getActorAnimVar(Engineer,0)")
        self.assertEqual(robot.read(), "getActorAnimVar(Robot,0)")
        self.assertEqual(engineer.write(-513), ("setCurrentActor(Engineer);",
                                                "setActorAnimVar(0,-513);",
                                                "setCurrentActor(VAR_EGO);"))

    def test_exposes_the_last_actual_slot_without_narrowing_its_words(self):
        end = ActorLocalValue("Engineer", 27)
        self.assertEqual(end.read(), "getActorAnimVar(Engineer,26)")
        self.assertIn("setActorAnimVar(26,32767);", end.write(32767))
        self.assertIn("setActorAnimVar(26,-32768);", end.write(-32768))
        for value in (True, 32768, -32769):
            with self.subTest(value=value), self.assertRaises(ValueError):
                end.write(value)
        for slot in (True, 0, 28):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                ActorLocalValue("Engineer", slot)

    def test_normal_author_fields_persist_and_link_native_reads_and_writes(self):
        from adventure_studio.scumm_actor_local_value import ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from station_actor_local_value_scenario import PANEL, READBACK, ROOM, seed

        story, raw = seed()
        actor, slot, name, value = READBACK[0]
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_VALUE_SET_KIND, actor, None, None, value, slot)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", ACTOR_VALUE_READ_KIND, actor, None, "var:" + name, None, slot)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        put = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 0)
        read = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Pull", 0)
        self.assertEqual((put[0], put[1], put[4], put[5]), (ACTOR_VALUE_SET_KIND, actor, value, slot))
        self.assertEqual((read[0], read[1], read[3], read[5]), (ACTOR_VALUE_READ_KIND, actor, "var:"+name, slot))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertNotIn(f"if (getActorRoom({actor}) == VAR_ROOM) {{ setCurrentActor({actor})", emitted)
        self.assertIn("setActorAnimVar(0,-513);", emitted)
        self.assertIn(f"ASGameVar_{name} = getActorAnimVar({actor},0);", emitted)
