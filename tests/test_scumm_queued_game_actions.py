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

    def test_authored_command_queues_selected_verb_and_object_after_the_current_sentence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import edit_room_cue_action
        from station_authored_player_command_scenario import seed, ROOM, TARGET, PLAYER_VERB

        _, raw, cue_id = seed()
        kind = "Spieleraktion einplanen"
        raw = edit_room_cue_action(raw, ROOM, cue_id, "steps", "append",
                                   kind=kind, target_id=TARGET, source=PLAYER_VERB)
        document = parse_document(raw)
        command = next(cue.steps[-1] for cue in document.room_cues if cue.id == cue_id)
        self.assertEqual((command.verb, command.target), (PLAYER_VERB, TARGET))
        self.assertEqual(parse_document(canonical_json(document)), document)
        room = next(item for item in document.rooms if item.name == ROOM)
        output = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                             document.actors, document.costumes, room,
                                             inventory_rooms=document.rooms, room_cues=document.room_cues)
        self.assertLess(output.index(f"object {TARGET};"), output.index("local script ASRoomCue"))
        self.assertRegex(output, rf"waitForSentence\(\);\s+if \(VAR_ROOM == {ROOM}\) doSentence\({PLAYER_VERB},{TARGET},0,0\);")
        for section, target, verb in (("steps", "AbsentObject", PLAYER_VERB),
                                       ("steps", TARGET, "startScript"),
                                       ("on_cancel", TARGET, PLAYER_VERB)):
            with self.assertRaises(ValueError):
                edit_room_cue_action(raw, ROOM, cue_id, section, "append",
                                     kind=kind, target_id=target, source=verb)
