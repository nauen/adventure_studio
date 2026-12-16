from unittest import TestCase

from adventure_studio.scumm_cue_handoff import cue_handoff_targets, emit_cue_handoff, validate_cue_handoffs
from adventure_studio.scumm_project import DelayStep, RoomCue


def cue(cue_id, *, room="Service", steps=(), **options):
    return RoomCue(room, cue_id, cue_id, steps, **options)


class CueHandoff(TestCase):
    def test_local_references_are_resolved_in_the_source_room(self):
        source = cue("Inspect", handoff_to="Result")
        local = cue("Result")
        elsewhere = cue("Result", room="Control")
        named = cue("Independent", room="Control", scope="game")
        self.assertEqual(cue_handoff_targets(source, (local, elsewhere, named)), (local, named))
        self.assertEqual(cue_handoff_targets(named, (local, elsewhere, named)), (named,))
        validate_cue_handoffs((source, local, elsewhere, named))
        with self.assertRaisesRegex(ValueError, "erreichbaren"):
            validate_cue_handoffs((source, elsewhere, named))

    def test_reject_only_cycles_without_a_native_yield(self):
        with self.assertRaisesRegex(ValueError, "Schleife"):
            validate_cue_handoffs((cue("Start", handoff_to="Start"),))
        with self.assertRaisesRegex(ValueError, "Schleife"):
            validate_cue_handoffs((cue("A", handoff_to="B"), cue("B", handoff_to="A")))
        validate_cue_handoffs((cue("A", handoff_to="B", steps=(DelayStep(1),)), cue("B", handoff_to="A")))
        validate_cue_handoffs((cue("A", handoff_to="B"), cue("B", handoff_to="C"), cue("C")))

    def test_early_loop_finish_before_delay_does_not_make_a_handoff_cycle_safe(self):
        from adventure_studio.scumm_cue_cases import CueCase, CueCases
        from adventure_studio.scumm_cue_repeat import CueRepeatAction

        condition = CueCases("Heat", (CueCase(1, (CueRepeatAction("finish"),)),))
        target = cue("B", handoff_to="A")
        with self.assertRaisesRegex(ValueError, "Schleife"):
            validate_cue_handoffs((cue("A", handoff_to="B", steps=(condition, DelayStep(1))), target))
        validate_cue_handoffs((cue("A", handoff_to="B", steps=(DelayStep(1), condition)), target))
        validate_cue_handoffs((cue("A", handoff_to="B", steps=(condition, DelayStep(1))), cue("B")))

    def test_transfer_keeps_native_flags_and_captured_values(self):
        self.assertEqual(emit_cue_handoff(cue("A", continue_during_scene=True, allow_parallel_starts=True), "Control::Target",
                                          ("ASGameVar_Signal",), "    "),
                         "    jumpToScript(3,Control::Target,[ASGameVar_Signal]);\n")

    def test_persist_reload_delete_guard_and_compile_the_authored_jump(self):
        from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_sequences import remove_room_cue, save_room_cue

        raw = canonical_json(GameDocument("Handoff", (scrolling_fixture(), destination_fixture())))
        raw, first = save_room_cue(raw, "Harbor", None, "Diagnose")
        raw, second = save_room_cue(raw, "Harbor", None, "Auswertung", continue_during_scene=True)
        raw, _ = save_room_cue(raw, "Harbor", first, "Diagnose", handoff_to=second)
        doc = parse_document(raw)
        self.assertEqual(doc.room_cues[0].handoff_to, second)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, room_cues=doc.room_cues)
        self.assertIn("jumpToScript(1,ASRoomCue1,[]);", source)
        self.assertLess(source.index("local script ASRoomCue1();"), source.index("jumpToScript("))
        with self.assertRaisesRegex(ValueError, "Übergabe"):
            remove_room_cue(raw, "Harbor", second)
        raw, _ = save_room_cue(raw, "Harbor", first, "Diagnose", handoff_to="")
        self.assertIsNone(parse_document(remove_room_cue(raw, "Harbor", second)).room_cues[0].handoff_to)
