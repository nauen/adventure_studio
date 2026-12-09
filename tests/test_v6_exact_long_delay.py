"""A valid editor delay must not be narrowed by the compiler's push operand."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_live_state_notice_scenario import ROOM, PANEL, seed


class ExactLongDelay(TestCase):
    def test_long_whole_minutes_and_seconds_never_emit_a_truncated_literal(self):
        _, raw = seed()
        key = (ROOM, PANEL, "Pull")
        raw = append_sequence_step(raw, *key, "Warten", None, None, None, 32767)
        raw = append_sequence_step(raw, *key, "Warten", None, None, None, 32768)
        raw = append_sequence_step(raw, *key, "Warten", None, None, None, 36000)
        self.assertEqual(sequence_step_fields(raw, "|".join(key), 2)[4], 32768)
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn("delaySeconds(32767);", emitted)
        self.assertNotIn("delaySeconds(32768);", emitted)
        self.assertIn("delayMinutes(600);", emitted)
