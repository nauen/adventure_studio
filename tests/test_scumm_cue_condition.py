from unittest import TestCase

from adventure_studio.scumm_cue_condition import ContinueCueIf


class CueConditionContract(TestCase):
    def test_native_current_value_is_not_captured_at_start(self):
        def symbol(name):
            return "ASGameVar_" + name

        self.assertEqual(ContinueCueIf("Pressure", ">=", 2).scummc(symbol),
                         "unless (ASGameVar_Pressure >= 2) return;")
        self.assertEqual(ContinueCueIf("Pressure", "!=", "Target").scummc(symbol),
                         "unless (ASGameVar_Pressure != ASGameVar_Target) return;")

    def test_rejects_noncode_data(self):
        for inputs in (("Pressure", "and", 2), ("Pressure", "==", True),
                       ("Pressure", "<", 32768), ("Pressure", "==", "X);"), ("", "<", 2)):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                ContinueCueIf(*inputs)

    def test_roundtrip_uses_runtime_value_after_wait_and_before_continuation(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import edit_room_cue_action
        from check_v6_live_cue_condition import verify
        from station_live_cue_condition_fixture import CUE, CURRENT, NEEDED, REACHED, ROOM, seed

        _, raw = seed()
        d = parse_document(raw)
        [cue] = [row for row in d.room_cues if row.label == CUE]
        edited = edit_room_cue_action(raw, ROOM, cue.id, "steps", "replace", 1,
                                      kind=CONTINUE_CUE_KIND, target_id="var:" + CURRENT, source="var:" + NEEDED)
        verify(edited)
        doc = parse_document(edited)
        self.assertEqual(canonical_json(doc), edited)
        room = next(row for row in doc.rooms if row.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               room_cues=doc.room_cues)
        expected = f"unless (ASGameVar_{CURRENT} == ASGameVar_{NEEDED}) return;"
        block = emitted.split(expected, 1)
        self.assertIn("delaySeconds(3);", block[0])
        self.assertIn(f"ASGameVar_{REACHED} = 1;", block[1])
        with self.assertRaisesRegex(ValueError, "nicht zur Aktion beim Stoppen"):
            edit_room_cue_action(edited, ROOM, cue.id, "on_cancel", "append", kind=CONTINUE_CUE_KIND,
                                 target_id="var:" + CURRENT, amount=0)
