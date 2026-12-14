"""Model and compiler contracts: temp values are neither globals nor call results."""
from dataclasses import replace
from importlib.util import find_spec
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_local_layout import CueTemporaryValue
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document, room_cue_layout
from adventure_studio.studio_sequences import ROOM_CUE_START, append_sequence_step, save_room_cue
from test_native_object_script_running import source_fixture


class TemporaryCueContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.raw = source_fixture()

    def fixture(self):
        raw, cue_id = save_room_cue(self.raw, "Service", None, "Wartungsprüfung",
                                    allow_parallel_starts=True)
        for verb in ("Open", "Pull"):
            raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_CUE_START,
                                       None, None, cue_id, None)
        doc = parse_document(raw)
        cue = doc.room_cues[0]
        steps = (CueTemporaryValue("Zwischenwert", "start-value", "ProbeInput"),
                 CueTemporaryValue("Zwischenwert", "add", 1),
                 CueTemporaryValue("Zwischenwert", "publish", "ProbeResult"))
        return doc, cue, steps

    def test_roundtrip_uses_local_name_and_shifts_the_repetition_slot(self):
        doc, cue, steps = self.fixture()
        result = parse_document(canonical_json(replace(doc, room_cues=(replace(cue, steps=steps, repetitions=2),))))
        self.assertEqual(result.room_cues[0].steps, steps)
        self.assertEqual(room_cue_layout(result.room_cues[0]).repeat_address(), 0x4002)
        names = game_variable_names(result)
        self.assertIn("ProbeInput", names)
        self.assertIn("ProbeResult", names)
        self.assertNotIn("Zwischenwert", names)
        room = next(item for item in result.rooms if item.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            result.interaction_sequences, result.actors, result.costumes,
                                            room, result.sound_assets, room_cues=result.room_cues)
        self.assertIn("local script ASRoomCue0(int ASCueInput0)", src)
        self.assertLess(src.index("int ASCueLocal0;"), src.index("int ASCueIteration;"))
        self.assertIn("ASCueLocal0 = ASCueInput0;", src)
        self.assertIn("ASCueLocal0 += 1;", src)
        self.assertIn("ASGameVar_ProbeResult = ASCueLocal0;", src)
        self.assertEqual(src.count("startScript(2,ASRoomCue0,[ASGameVar_ProbeInput]);"), 2)

    @unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_changing_action_does_not_clear_a_valid_temporary_choice(self):
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.scumm_cue_local_layout import CUE_TEMPORARY_LABELS
        doc, cue, steps = self.fixture()
        raw = canonical_json(replace(doc, room_cues=(replace(cue, steps=steps),)))
        handler = next(entry.fn for entry in make_app().fns.values()
                       if getattr(entry.fn, "__name__", "") == "refresh_temporary_operands")
        kind = next(label for label, op in CUE_TEMPORARY_LABELS.items() if op == "add")
        view = handler(raw, "Service", kind, cue.id, "Zwischenwert", None)
        self.assertEqual(view[0]["value"], "Zwischenwert")
        self.assertIn("Zwischenwert", view[0]["choices"])

    def test_no_read_from_missing_context_or_at_cancel(self):
        doc, cue, steps = self.fixture()
        with self.assertRaisesRegex(ValueError, "nicht zur Aktion beim Stoppen"):
            canonical_json(replace(doc, room_cues=(replace(cue, steps=steps, on_cancel=(steps[0],)),)))
        with self.assertRaisesRegex(ValueError, "temporären Wert dieses Ablaufs"):
            canonical_json(replace(doc, room_cues=(replace(cue, steps=(steps[-1],)),)))
        with self.assertRaisesRegex(ValueError, "Unsupported interaction sequence step"):
            sequences = (*doc.interaction_sequences[1:], replace(doc.interaction_sequences[0], steps=(steps[0],)))
            canonical_json(replace(doc, interaction_sequences=sequences))
