"""RED: a normal room notice contains a game value read when it is displayed."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_authored_player_command_scenario import seed, ROOM, PANEL


class LiveStateRoomNoticeContract(TestCase):
    def test_selects_live_numeric_value_without_decoding_literal_percent_as_code(self):
        _, raw, _ = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:ReactorPressure", 37)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Raummeldung anzeigen",
                                   "var:ReactorPressure", None, None, None, 120, 25,
                                   subtitle="Pressure (100%): ")
        document = parse_document(raw)
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Open", 1)
        self.assertEqual(fields[1], "var:ReactorPressure")
        room = next(item for item in document.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                             document.actors, document.costumes, room,
                                             inventory_rooms=document.rooms, room_cues=document.room_cues)
        self.assertIn('print("Pressure (100%%): %i{ASGameVar_ReactorPressure}");', source)

    def test_numeric_only_and_expanded_v6_buffer(self):
        from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice

        only = RoomNoticeStep("", value_name="Pressure")
        self.assertIn('print("%i{ASGameVar_Pressure}");',
                      emit_room_notice(only, "", value_symbol="ASGameVar_Pressure"))
        full = RoomNoticeStep("a" * 498, value_name="Pressure", suffix=" b")
        self.assertIn('%i{ASGameVar_Pressure} b', emit_room_notice(full, "", value_symbol="ASGameVar_Pressure"))
        with self.assertRaisesRegex(ValueError, "511"):
            RoomNoticeStep("a" * 499, value_name="Pressure", suffix=" b")
        with self.assertRaisesRegex(ValueError, "Spielvariable"):
            RoomNoticeStep("100%", value_name="Pressure}x")
        with self.assertRaisesRegex(ValueError, "Spielvariable"):
            RoomNoticeStep("100%", presentation="modal", value_name="Pressure")
        with self.assertRaisesRegex(ValueError, "Spielvariablensymbol"):
            emit_room_notice(only, "", value_symbol="ASGameVar_Other")

    def test_literal_syntax_and_spaces_stay_in_both_fragments(self):
        from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice

        step = RoomNoticeStep('Text %i{Literal} ', value_name="Pressure", suffix=' bar %"')
        self.assertIn(r'print("Text %%i{Literal} %i{ASGameVar_Pressure} bar %%\"");',
                      emit_room_notice(step, "", value_symbol="ASGameVar_Pressure"))
