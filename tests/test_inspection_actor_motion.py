"""One real test point can inspect actor position without author variables."""
from unittest import TestCase

from adventure_studio.scumm_native_inspection import NativeInspectionPoint, bind_inspection_point, inspection_value_choices
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import _identity
from station_live_state_notice_scenario import ROOM, PANEL, seed


class ActorMotionInspectionTest(TestCase):
    def test_selects_live_coordinates_and_movement_for_an_existing_actor(self):
        _, raw = seed()
        document = parse_document(raw)
        actor = next(actor for actor in document.actors if actor.room == ROOM)
        sequence = next(s for s in document.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        identity = _identity(sequence)
        choices = {value: label for label, value in inspection_value_choices(document, identity)}
        for name, reader in (("x", "getObjectX"), ("y", "getObjectY"), ("moving", "isActorMoving")):
            with self.subTest(name=name):
                key = f"inspection-actor-{name}:{actor.id}"
                self.assertIn(actor.display_name or actor.id, choices[key])
                point = NativeInspectionPoint(identity, key, "stationtest1")
                self.assertIs(bind_inspection_point(document, document.interaction_sequences, point)[0], sequence)
                for phase in ("before", "after"):
                    source = point.marker_commands(phase, "")
                    expected = f"{reader}({actor.id})"
                    self.assertIn(expected, source)
                    self.assertIn("ASInspectionValue", source)
                    self.assertNotIn("ASGameVar_", source)

    def test_rejects_missing_actor_and_syntax_instead_of_sampling_other_subject(self):
        _, raw = seed()
        document = parse_document(raw)
        sequence = next(s for s in document.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        identity = _identity(sequence)
        with self.assertRaisesRegex(ValueError, "Spielwert"):
            bind_inspection_point(document, document.interaction_sequences,
                                  NativeInspectionPoint(identity, "inspection-actor-y:NotAnActor", "stationtest1"))
        with self.assertRaises(ValueError):
            NativeInspectionPoint(identity, "inspection-actor-x:Bad);", "stationtest1")

    def test_motion_value_is_human_readable(self):
        point = NativeInspectionPoint("Room|Panel|Close", "inspection-actor-moving:Technician", "stationtest1")
        self.assertEqual((point.display_value(0), point.display_value(1)), ("nein", "ja"))

    def test_room_reading_uses_linked_symbols_and_displays_only_project_names(self):
        _, raw = seed()
        document = parse_document(raw)
        actor = next(actor for actor in document.actors if actor.room == ROOM)
        sequence = next(s for s in document.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        identity = _identity(sequence)
        key = f"inspection-actor-room:{actor.id}"
        self.assertIn((f"Figur: aktueller Raum: {actor.display_name or actor.id}", key),
                      inspection_value_choices(document, identity))
        point = NativeInspectionPoint(identity, key, "stationtest1")
        _, bound, _ = bind_inspection_point(document, document.interaction_sequences, point)
        self.assertIn(f"getActorRoom({actor.id})", bound.marker_commands("after", ""))
        for index, room in enumerate(document.rooms, 1):
            self.assertIn(f"== {room.name}) ASInspectionValue = {index};", bound.marker_commands("after", ""))
            self.assertEqual(bound.display_value(index), room.name)
        self.assertEqual(bound.display_value(0), "in keinem Raum")
        self.assertEqual(bound.display_value(-1), "unbekannter Raum")


    def test_room_watch_forward_declares_only_missing_linker_symbols(self):
        from adventure_studio.scumm_native_inspection import declare_inspection_rooms

        _, raw = seed()
        document = parse_document(raw)
        actor = next(a for a in document.actors if a.room == ROOM)
        identity = f"{ROOM}|{PANEL}|Close"
        point = NativeInspectionPoint(identity, f"inspection-actor-room:{actor.id}", "stationtest1")
        inspected = bind_inspection_point(document, document.interaction_sequences, point)
        source = f"room Reactor;\nroom {ROOM} {{\n}}"
        header = "room Airlock;"
        updated = declare_inspection_rooms(source, header, inspected)
        self.assertEqual(updated.count("room Reactor;"), 1)
        self.assertNotIn("room Airlock;", updated)
        self.assertNotIn(f"room {ROOM};", updated)
        for room in document.rooms:
            if room.name not in (ROOM, "Airlock", "Reactor"):
                self.assertIn(f"room {room.name};", updated)
                self.assertLess(updated.index(f"room {room.name};"), updated.index(f"room {ROOM} {{"))
