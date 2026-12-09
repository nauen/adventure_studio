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
