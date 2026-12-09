from unittest import TestCase

from adventure_studio.scumm_room_membership import (
    install_room_object_membership, room_object_membership_expression,
)


class RoomMembershipSource(TestCase):
    def test_reference_is_a_named_linked_object_without_a_free_room_operand(self):
        for symbol in ("Lamp", "Control::Lamp"):
            with self.subTest(symbol=symbol):
                yes = room_object_membership_expression(symbol, True)
                self.assertEqual(yes, f"ResRoom::ASRoomObjectLoaded({symbol})")
                self.assertEqual(room_object_membership_expression(symbol, False), "!" + yes)
        for malformed in ("123", "Lab;Lamp", "Lab::", "Lab::Lamp::Port"):
            with self.assertRaises(ValueError):
                room_object_membership_expression(malformed, True)

    def test_native_helper_cleans_up_and_restores_input_register_before_return(self):
        source, header = install_room_object_membership(
            "room ResRoom {\n    script main (int bootParam) {}\n}\n", "room ResRoom;\n")
        self.assertIn("ASRoomMembershipReturnSlot @254", source)
        self.assertIn("slot < actualObjects[0] && !found", source)
        self.assertEqual(source.count("getRoomObjects(VAR_ROOM)"), 1)
        self.assertLess(source.index("undim(actualObjects);"), source.index("VAR_KEYPRESS = previousKey;"))
        self.assertLess(source.index("VAR_KEYPRESS = previousKey;"), source.index("return found;"))
        self.assertIn("script ResRoom::ASRoomObjectLoaded;", header)

    def test_scoped_subjects_round_trip_and_generate_room_imports(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import sequence_choices, sequence_condition_form, set_sequence_condition
        from station_room_membership_scenario import membership_fixture, ROOM, PANEL, QUERY, TARGET

        _, seed, edited = membership_fixture()
        doc = parse_document(edited)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        room = next(item for item in doc.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                             doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"object {TARGET};", source)
        self.assertIn(f"if(ResRoom::ASRoomObjectLoaded({TARGET}))", source)
        self.assertIn(f"if(!ResRoom::ASRoomObjectLoaded({TARGET}))", source)
        token = f"native:room-object-loaded:{TARGET}:loaded"
        key = next(value for label, value in sequence_choices(edited)
                   if label.startswith(f"{ROOM} / {PANEL} / {QUERY}") and "nicht geladen" not in label)
        self.assertEqual(sequence_condition_form(doc, key)[0], token)
        with self.assertRaisesRegex(ValueError, "Objekt"):
            set_sequence_condition(seed, f"{ROOM}|{PANEL}|{QUERY}",
                                   "native:room-object-loaded:Control::Missing:loaded", None)
