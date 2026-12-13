"""A named Boolean condition stays a bit in the reusable background workflow."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND, BranchCue
from adventure_studio.scumm_project import parse_document, puzzle_flag_form_choices, puzzle_flag_symbol
from adventure_studio.studio_sequences import _step_fields, edit_room_cue_action
from station_live_cue_condition_fixture import CUE, ROOM, seed


class CuePuzzleFlagConditions(TestCase):
    def setUp(self):
        _, self.raw = seed()
        self.cue_id = next(c.id for c in parse_document(self.raw).room_cues if c.label == CUE)
        self.raw = self.edit(self.raw, kind="Spielmarke setzen", target_id="Siegel geprüft")
        self.form = dict(puzzle_flag_form_choices(parse_document(self.raw)))

    def edit(self, raw, *, operation="append", position=None, path=(), **options):
        return edit_room_cue_action(raw, ROOM, self.cue_id, "steps", operation, position,
                                    branch_path=path, **options)

    def test_existing_if_else_uses_named_flag_and_keeps_both_paths_on_edit(self):
        raw = self.edit(self.raw, kind=BRANCH_CUE_KIND,
                        target_id=self.form["Siegel geprüft: nicht gesetzt"])
        index = len(next(c.steps for c in parse_document(raw).room_cues if c.id == self.cue_id)) - 1
        raw = self.edit(raw, path=((index, "when_true"),), kind="Warten", amount=2)
        raw = self.edit(raw, path=((index, "when_false"),), kind="Warten", amount=3)
        raw = self.edit(raw, operation="replace", position=index, kind=BRANCH_CUE_KIND,
                        target_id=self.form["Siegel geprüft: gesetzt"])
        d = parse_document(raw)
        cue = next(c for c in d.room_cues if c.id == self.cue_id)
        branch = cue.steps[index]
        self.assertIsInstance(branch, BranchCue)
        self.assertEqual(_step_fields(branch)[3], self.form["Siegel geprüft: gesetzt"])
        self.assertEqual(branch.describe(), "Spielmarke Siegel geprüft gesetzt")
        self.assertEqual((len(branch.when_true), len(branch.when_false)), (1, 1))
        room = next(r for r in d.rooms if r.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, d.interaction_sequences,
                                            d.actors, d.costumes, room, d.sound_assets,
                                            room_cues=d.room_cues)
        self.assertIn(f"if ({puzzle_flag_symbol(branch.name)} == 1)", text)

    def test_guard_keeps_an_explicit_unset_state(self):
        raw = self.edit(self.raw, kind=CONTINUE_CUE_KIND,
                        target_id=self.form["Siegel geprüft: nicht gesetzt"])
        guard = next(c.steps[-1] for c in parse_document(raw).room_cues if c.id == self.cue_id)
        self.assertEqual((guard.operator, guard.value), ("==", 0))

    def test_numeric_comparisons_cannot_use_flags_as_words(self):
        for name, operator, value in (("Pressure", "==", "flag:Lock"),
                                      ("flag:Lock", ">", 0),
                                      ("flag:Lock", "==", 2),
                                      ("flag:Lock", "==", "Pressure")):
            with self.subTest(name=name, operator=operator, value=value):
                with self.assertRaises(ValueError):
                    BranchCue(name, operator, value)
