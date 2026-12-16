"""A valid editor delay must not be narrowed by the compiler's push operand."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import MAX_NATIVE_DELAY_SECONDS, parse_document
from adventure_studio.studio_sequences import (append_sequence_step, edit_room_cue_action, save_room_cue, sequence_step_fields)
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
        self.assertIn("delaySeconds(((VAR_ROOM - VAR_ROOM + 0) * 1000 + 32) * 1000 + 768);", emitted)
        self.assertIn("delayMinutes(600);", emitted)
        minute = parse_document(append_sequence_step(raw, *key, "Warten", None, None, None, 60))
        self.assertIn("delayMinutes(1);", inject_interaction_sequences(
            scummc_room_source(room), ROOM, minute.interaction_sequences, doc.actors, doc.costumes, room,
            inventory_rooms=doc.rooms))

    def test_exact_native_timer_limit_in_background_and_interaction(self):
        _, raw = seed()
        raw, cue_id = save_room_cue(raw, ROOM, None, "Wartezeit")
        for seconds in (32768, 36000, 3932100, MAX_NATIVE_DELAY_SECONDS):
            raw = edit_room_cue_action(raw, ROOM, cue_id, "steps", "append", kind="Warten", amount=seconds)
        key = (ROOM, PANEL, "Pull")
        raw = append_sequence_step(raw, *key, "Warten", None, None, None, MAX_NATIVE_DELAY_SECONDS)
        with self.assertRaisesRegex(ValueError, "Timergrenze"):
            append_sequence_step(raw, *key, "Warten", None, None, None, MAX_NATIVE_DELAY_SECONDS + 1)
        with self.assertRaisesRegex(ValueError, "Timergrenze"):
            edit_room_cue_action(raw, ROOM, cue_id, "steps", "append", kind="Warten",
                                 amount=MAX_NATIVE_DELAY_SECONDS + 1)
        doc = parse_document(raw)
        self.assertEqual([step.seconds for step in doc.room_cues[-1].steps],
                         [32768, 36000, 3932100, MAX_NATIVE_DELAY_SECONDS])
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms,
                                               room_cues=doc.room_cues)
        self.assertIn("delayMinutes(65535);", emitted)
        self.assertEqual(emitted.count("delaySeconds(((VAR_ROOM - VAR_ROOM + 35) * 1000 + 791) * 1000 + 394);"), 2)
