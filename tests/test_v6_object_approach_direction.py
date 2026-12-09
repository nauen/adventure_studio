"""Contract for the classic room object's native direction, not actor facing."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from station_live_state_notice_scenario import ROOM, seed


class ObjectApproachDirection(TestCase):
    def test_authored_cardinal_directions_reach_the_native_object_resource(self):
        _, raw = seed()
        room = next(room for room in parse_document(raw).rooms if room.name == ROOM)
        original = room.hotspots[0]
        self.assertNotIn("        dir = ", scummc_room_source(room))
        for direction, native in (("W", 0), ("E", 1), ("S", 2), ("N", 3)):
            with self.subTest(direction=direction):
                field = replace(original, approach_direction=direction)
                authored = replace(room, hotspots=(field, *room.hotspots[1:]))
                section = scummc_room_source(authored).split(f"object {original.id} {{", 1)[1]
                self.assertIn(f"        dir = {native};", section.split("    }", 1)[0])

    def test_roundtrip_story_sync_and_clear_only_change_the_object(self):
        from adventure_studio.studio_sequences import author_object_approach_direction, compose_story_project

        story, raw = seed()
        room = next(room for room in parse_document(raw).rooms if room.name == ROOM)
        subject = room.hotspots[0].id
        edited = author_object_approach_direction(raw, ROOM, subject, "W")
        merged = compose_story_project(story, edited)
        def selected(value):
            return next(h for r in parse_document(value).rooms if r.name == ROOM
                        for h in r.hotspots if h.id == subject)
        self.assertEqual(selected(merged), replace(selected(raw), approach_direction="W"))
        self.assertEqual(author_object_approach_direction(edited, ROOM, subject, None), raw)
        with self.assertRaisesRegex(ValueError, "Himmelsrichtung"):
            author_object_approach_direction(raw, ROOM, subject, "NW")

    def test_query_is_guarded_and_west_is_distinct_from_missing(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import OBJECT_DIRECTION_VALUE_KIND
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields

        _, raw = seed()
        key = (ROOM, "StatusPanel", "Pull")
        raw = append_sequence_step(raw, *key, OBJECT_DIRECTION_VALUE_KIND,
                                   "Door2", None, "var:Facing", None)
        doc = parse_document(raw)
        fields = sequence_step_fields(raw, "|".join(key), 1)
        self.assertEqual(fields[:4], (OBJECT_DIRECTION_VALUE_KIND, "Door2", None, "var:Facing"))
        room = next(room for room in doc.rooms if room.name == ROOM)
        actual = inject_interaction_sequences(scummc_room_source(room), ROOM,
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               room, inventory_rooms=doc.rooms)
        self.assertIn("if (getObjectOwner(Door2) == 15 && getObjectX(Door2) >= 0) "
                      "{ ASGameVar_Facing = getObjectDir(Door2); } "
                      "else { ASGameVar_Facing = -1; }", actual)
        with self.assertRaisesRegex(ValueError, "Objekt aus diesem Raum"):
            append_sequence_step(raw, *key, OBJECT_DIRECTION_VALUE_KIND,
                                 "NotInService", None, "var:Facing", None)
