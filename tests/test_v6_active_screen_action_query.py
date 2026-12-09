"""RED: sample the real native, enabled playfield action under the pointer."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_authored_player_command_scenario import seed, ROOM, PANEL

KIND = "Spielaktion unter dem Mauszeiger speichern"


class ActiveScreenActionQueryContract(TestCase):
    def test_saves_current_enabled_action_instead_of_synthesizing_a_click(self):
        _, raw, _ = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None, "var:HoverAction", None)
        document = parse_document(raw)
        self.assertEqual(parse_document(canonical_json(document)), document)
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 0)
        self.assertEqual((fields[0], fields[3]), (KIND, "var:HoverAction"))
        room = next(item for item in document.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                             document.actors, document.costumes, room,
                                             inventory_rooms=document.rooms, room_cues=document.room_cues)
        self.assertIn("ASGameVar_HoverAction = getVerbAt(VAR_MOUSE_X,VAR_MOUSE_Y);", source)
