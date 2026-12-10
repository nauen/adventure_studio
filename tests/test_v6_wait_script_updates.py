"""Frame-counted waits do not collapse into seconds in the v6 exporter."""
from unittest import TestCase

from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_live_state_notice_scenario import PANEL, ROOM, seed


class NativeWaitScriptUpdates(TestCase):
    def test_existing_interaction_editor_stores_native_update_count(self):
        _, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielbilder warten",
                                   None, None, None, 65535)
        self.assertEqual(sequence_step_fields(raw, f"{ROOM}|{PANEL}|Pull", 1)[4], 65535)
        document = parse_document(raw)
        room = next(item for item in document.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                               document.actors, document.costumes, room,
                                               inventory_rooms=document.rooms)
        self.assertIn("breakXTimes(65535);", emitted)
