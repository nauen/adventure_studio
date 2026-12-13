from unittest import TestCase

from adventure_studio.scumm_cue_repeat import checked_repetitions, emit_cue_repeat, positive_operand


class CueRepeatTests(TestCase):
    def test_existing_default_remains_byte_equal(self):
        body = "        breakXTimes(15);\n"
        self.assertEqual(emit_cue_repeat(1, body, "        "), body)
        self.assertEqual(emit_cue_repeat(4, "", "        "), "")

    def test_reuses_steps_and_yields_only_between_iterations(self):
        body = "        ASGameVar_Proof += 1;\n"
        source = emit_cue_repeat(3, body, "        ")
        self.assertEqual(source.count("ASGameVar_Proof += 1;"), 1)
        self.assertIn("int ASCueIteration;", source)
        self.assertIn("ASCueIteration < 3", source)
        self.assertIn("if (ASCueIteration + 1 < 3) breakScript();", source)

    def test_emitted_components_fit_actual_native_push_width(self):
        import re
        for number in (1, 32767, 32768, 65535, 65536, 2 ** 31 - 1):
            expression = positive_operand(number)
            self.assertTrue(all(int(n) <= 32767 for n in re.findall(r"\d+", expression)))
            self.assertTrue(re.fullmatch(r"[\d ()*+]+", expression))
            self.assertEqual(eval(expression, {"__builtins__": {}}), number)
        for invalid in (False, None, 1.0, "4", 0, -1, 2 ** 31):
            with self.assertRaises(ValueError):
                checked_repetitions(invalid)

    def test_open_ended_boundaries_can_finish_or_yield_and_recheck(self):
        from adventure_studio.scumm_cue_repeat import CueRepeatAction

        indentation = "        "
        finish = CueRepeatAction("finish").scummc(1, indentation, until_stopped=True)
        skip = CueRepeatAction("next").scummc(1, indentation, until_stopped=True)
        source = emit_cue_repeat(1, finish + skip, indentation,
                                 until_stopped=True, has_boundary_actions=True)
        self.assertIn("ASRepeatCue: while (1)", source)
        self.assertIn("break ASRepeatCue;", source)
        self.assertIn("breakScript();\n            continue ASRepeatCue;", source)
        self.assertNotIn("ASCueIteration", source)
        self.assertNotIn("ASRepeatCue", emit_cue_repeat(1, "        wait();\n",
                                                       indentation, until_stopped=True))

    def test_exact_native_jump_distances_in_compiled_room(self):
        from adventure_studio.scumm_cue_repeat import _loop_edges, verify_compiled_cue_repeats

        def chunk(tag, payload):
            return tag + (len(payload) + 8).to_bytes(4, "big") + payload

        def room(instructions, scope="room", captures=0, repetitions=3, wrong=False):
            prefix, tail, back = _loop_edges(captures, repetitions)
            end = len(prefix) + 2 + len(instructions) + len(tail) + 2
            encode = lambda distance: (distance & 65535).to_bytes(2, "little")
            code = (prefix + encode(end - len(prefix) - 2 + int(wrong)) + instructions
                    + tail + encode(back - end) + b"\x66")
            kind = b"lscr" if scope == "room" else b"scrp"
            return chunk(b"room", b"\x06" + chunk(kind, b"\xc8\x00" + chunk(b"scob", code)))

        verify_compiled_cue_repeats(room(b"\x6c"), [("room", 0, 3)])
        verify_compiled_cue_repeats(room(b"\x6c", "game", 15, 32768), [("game", 15, 32768)])
        with self.assertRaisesRegex(ValueError, "Sprungziele"):
            verify_compiled_cue_repeats(room(b"\x6c", wrong=True), [("room", 0, 3)])
        with self.assertRaisesRegex(ValueError, "zu lang"):
            verify_compiled_cue_repeats(room(b"\x6c" * 32768), [("room", 0, 3)])
        with self.assertRaisesRegex(ValueError, "nicht alle"):
            verify_compiled_cue_repeats(room(b"\x6c"), [("room", 0, 3), ("room", 0, 3)])

    def test_selected_cue_roundtrips_with_legacy_once_as_default(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import save_room_cue
        from station_cue_repeat_fixture import LABEL, ROOM, seed

        _, initial = seed()
        original = parse_document(initial)
        [cue] = [row for row in original.room_cues if row.label == LABEL]
        self.assertEqual(cue.repetitions, 1)
        self.assertEqual(initial, save_room_cue(initial, ROOM, cue.id, LABEL, repetitions=1)[0])
        raw, _ = save_room_cue(initial, ROOM, cue.id, LABEL, repetitions=3)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(next(row for row in doc.room_cues if row.id == cue.id).repetitions, 3)
        room = next(row for row in doc.rooms if row.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               room_cues=doc.room_cues)
        loop = emitted.split("int ASCueIteration;", 1)[1]
        self.assertLess(loop.index("ASCueIteration < 3"), loop.index("ASGameVar_WarningPasses"))
        self.assertIn("if (ASCueIteration + 1 < 3) breakScript();", loop)

    def test_continuous_cue_yields_on_every_pass_and_preserves_a_live_exit(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
        from station_cue_repeat_fixture import COUNT, LABEL, ROOM, seed

        _, initial = seed()
        original = parse_document(initial)
        cue = next(row for row in original.room_cues if row.label == LABEL)
        raw, _ = save_room_cue(initial, ROOM, cue.id, LABEL, repeat_until_stopped=True)
        raw = edit_room_cue_action(raw, ROOM, cue.id, "steps", "append", kind="Ablauf nur fortsetzen, wenn",
                                   target_id="var:" + COUNT, amount=5, comparison="<")
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertTrue(next(row for row in doc.room_cues if row.id == cue.id).repeat_until_stopped)
        room = next(row for row in doc.rooms if row.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               room_cues=doc.room_cues)
        loop = emitted.split("while (1) {", 1)[1]
        self.assertLess(loop.index("unless (ASGameVar_WarningPasses < 5) return;"), loop.index("breakScript();"))
        self.assertNotIn("int ASCueIteration;", emitted)

    def test_signed_native_jumps_and_cooperative_tail_in_an_open_loop(self):
        from adventure_studio.scumm_cue_repeat import _check_script_edges

        def compiled(n, wrong=0):
            body = bytes((0x6C,)) * n
            size = 5 + len(body) + 4
            word = lambda offset: (offset & 65535).to_bytes(2, "little")
            return b"\x00\x01\x5d" + word(size - 5 + wrong) + body + b"\x6c\x73" + word(-size) + b"\x66"

        self.assertTrue(_check_script_edges(compiled(7), 0, None))
        self.assertFalse(_check_script_edges(compiled(7)[:-5] + b"\x00" + compiled(7)[-4:], 0, None))
        with self.assertRaisesRegex(ValueError, "Sprungziele"):
            _check_script_edges(compiled(7, 1), 0, None)
        with self.assertRaisesRegex(ValueError, "zu lang"):
            _check_script_edges(compiled(32768), 0, None)
