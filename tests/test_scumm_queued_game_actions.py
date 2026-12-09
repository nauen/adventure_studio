from unittest import TestCase

from adventure_studio.scumm_queued_game_actions import QueuedGameActionStep


class QueuedGameActions(TestCase):
    def test_wait_and_stop_emit_distinct_native_commands(self):
        self.assertEqual(QueuedGameActionStep("wait").scummc("    "), "    waitForSentence();\n")
        self.assertEqual(QueuedGameActionStep("stop").scummc("    "), "    stopSentence();\n")

    def test_a_raw_command_is_not_an_author_operand(self):
        for unknown in ("", "startScript", "stopSentence()", None):
            with self.assertRaises(ValueError):
                QueuedGameActionStep(unknown)

    def test_normal_cue_actions_round_trip_and_compile_outside_the_sentence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_sequences import append_sequence_step, edit_room_cue_action
        from queued_game_actions_scenario import fixture, ROOM, PANEL, QUEUE_WAIT, QUEUE_STOP, WAIT

        _, seed, expected = fixture()
        document = parse_document(expected)
        cues = {cue.label: cue for cue in document.room_cues}
        self.assertEqual(cues[QUEUE_WAIT].steps[1], QueuedGameActionStep("wait"))
        self.assertEqual(cues[QUEUE_STOP].steps[1], QueuedGameActionStep("stop"))
        room = next(item for item in document.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                             document.actors, document.costumes, room,
                                             inventory_rooms=document.rooms, room_cues=document.room_cues)
        self.assertEqual(source.count("waitForSentence();"), 1)
        self.assertEqual(source.count("stopSentence();"), 1)
        self.assertIn("local script ASRoomCue", source)
        with self.assertRaisesRegex(ValueError, "eigenständigen Ablauf"):
            edit_room_cue_action(seed, ROOM, cues[QUEUE_WAIT].id, "on_cancel", "append", kind=WAIT)
        with self.assertRaisesRegex(ValueError, "Unsupported interaction sequence step"):
            append_sequence_step(seed, ROOM, PANEL, "LookAt", WAIT, None, None, None, None)
