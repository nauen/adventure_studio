from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, BranchCue
from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, SoundEffectStep
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.studio_sequences import edit_room_cue_action
from station_live_cue_condition_fixture import CUE, CURRENT, NEEDED, REACHED, ROOM, seed


class CueBranchContract(TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.raw = seed()
        d = parse_document(cls.raw)
        cls.cue = next(cue for cue in d.room_cues if cue.label == CUE)

    def test_edit_store_and_emit_one_inline_branch_before_common_tail(self):
        def edit(raw, section, operation, position=None, *, branch_path=(), **values):
            return edit_room_cue_action(raw, ROOM, self.cue.id, section, operation,
                                        position, branch_path=branch_path, **values)
        raw = edit(self.raw, "steps", "replace", 1, kind=BRANCH_CUE_KIND,
                   target_id="var:" + CURRENT, source="var:" + NEEDED)
        yes, no = ((1, "when_true"),), ((1, "when_false"),)
        raw = edit(raw, "steps", "append", branch_path=yes, kind="Warten", amount=2)
        for path, number in ((yes, 3), (no, 4)):
            raw = edit(raw, "steps", "append", branch_path=path, kind="Spielvariable setzen",
                       target_id="var:ChoiceResult", amount=number)
        raw = edit(raw, "steps", "replace", 1, kind=BRANCH_CUE_KIND,
                   target_id="var:" + CURRENT, source="var:" + NEEDED, comparison=">=")
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertIn("ChoiceResult", game_variable_names(doc))
        cue = next(cue for cue in doc.room_cues if cue.id == self.cue.id)
        self.assertEqual(cue.steps[1], BranchCue(CURRENT, ">=", NEEDED,
                         (DelayStep(2), SetGameVariableStep("ChoiceResult", 3)),
                         (SetGameVariableStep("ChoiceResult", 4),)))
        room = next(room for room in doc.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        expr = f"if (ASGameVar_{CURRENT} >= ASGameVar_{NEEDED})"
        self.assertEqual(text.count(expr), 1)
        self.assertIn("delaySeconds(3);", text.split(expr)[0])
        self.assertRegex(text, expr.replace("(", r"\(").replace(")", r"\)") +
                         r" \{\n\s+delaySeconds\(2\);\n\s+ASGameVar_ChoiceResult = 3;\n"
                         r"\s+\} else \{\n\s+ASGameVar_ChoiceResult = 4;\n"
                         r"\s+\}\n\s+ASGameVar_" + REACHED + r" = 1;")

    def test_resource_checks_reach_nested_branches(self):
        doc = parse_document(self.raw)
        bad = BranchCue(CURRENT, "==", 1, (), (BranchCue(CURRENT, "==", 2,
                        (SoundEffectStep("NotInRoom", "start"),)),))
        cue = replace(self.cue, steps=(bad,))
        doc = replace(doc, room_cues=tuple(cue if c.id == cue.id else c for c in doc.room_cues))
        with self.assertRaisesRegex(ValueError, "Wähle einen Ton aus diesem Raum"):
            parse_document(canonical_json(doc))

    def test_branch_does_not_run_as_cancellation_action(self):
        with self.assertRaisesRegex(ValueError, "nicht zur Aktion beim Stoppen"):
            edit_room_cue_action(self.raw, ROOM, self.cue.id, "on_cancel", "append",
                                 kind=BRANCH_CUE_KIND, target_id="var:" + CURRENT, amount=1)

    def test_nested_branch_picker_uses_same_structural_paths_as_edits(self):
        from adventure_studio.studio_room_cue_controls import _branch_lists

        nested = BranchCue(CURRENT, "==", 1, (DelayStep(1),))
        parent = BranchCue(CURRENT, "==", 2, (), (nested,))
        lists = _branch_lists((DelayStep(3), parent))
        self.assertEqual(list(lists), ["main", "1:when_true", "1:when_false",
                                       "1:when_false/0:when_true", "1:when_false/0:when_false"])
        self.assertEqual(lists["1:when_false/0:when_true"][1:],
                         (((1, "when_false"), (0, "when_true")), (DelayStep(1),)))
