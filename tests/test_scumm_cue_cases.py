from unittest import TestCase

from adventure_studio.scumm_cue_cases import CueCase, CueCases


def steps_text(steps, indent):
    return "".join(f"{indent}{step};\n" for step in steps)


class CueCasesTests(TestCase):
    def test_selects_once_and_leaves_each_case_before_common_actions(self):
        names = []

        def symbol(name):
            names.append(name)
            return "ASGameVar_" + name

        cases = CueCases("Signal", (CueCase(1, ("delaySeconds(2)", "Signal = 2")),
                                   CueCase(2, ())), ("Fallback()",))
        native = cases.scummc(symbol, steps_text, "  ") + "  Continue();\n"
        self.assertEqual(names, ["Signal"])
        self.assertEqual(native, """  switch (ASGameVar_Signal) {
      case 1:
          delaySeconds(2);
          Signal = 2;
          break;
      case 2:
          break;
      default:
          Fallback();
  }
  Continue();
""")

    def test_rejects_duplicate_values_instead_of_silently_hiding_a_case(self):
        with self.assertRaisesRegex(ValueError, "nur einmal"):
            CueCases("Signal", (CueCase(7, ()), CueCase(7, ("Ignored()",))))
        for value in (True, 32768, -32769, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                CueCase(value, ())

    def test_default_only_and_noop_need_no_native_selection(self):
        def unused(_):
            self.fail("Variable should not be read without cases")

        self.assertEqual(CueCases("Signal", (), ("Fallback()",)).scummc(unused, steps_text, " "),
                         " Fallback();\n")
        self.assertEqual(CueCases("Signal", ()).scummc(unused, steps_text, " "), "")


class SavedCueCasesTests(TestCase):
    def setUp(self):
        from station_live_cue_condition_fixture import CUE, seed
        from adventure_studio.scumm_project import parse_document
        self.story, raw = seed()
        self.original = parse_document(raw)
        self.index = next(i for i, cue in enumerate(self.original.room_cues) if cue.label == CUE)

    def replace_cue(self, actions, *, cancelling=False):
        from dataclasses import replace
        cues = list(self.original.room_cues)
        cue = cues[self.index]
        cues[self.index] = replace(cue, **({"on_cancel": actions} if cancelling else {"steps": actions}))
        return replace(self.original, room_cues=tuple(cues))

    def test_roundtrip_registers_values_and_emits_inside_one_background_script(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, canonical_json, game_variable_names
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

        selector = "PanelMode"
        one_case = (SetGameVariableStep(selector, 2), DelayStep(2))
        default = (SetGameVariableStep("FallbackPath", 1),)
        tail = SetGameVariableStep("SharedTail", 9)
        cases = CueCases(selector, (CueCase(1, one_case), CueCase(2, ())), default)
        updated = self.replace_cue((DelayStep(3), cases, tail))
        story, raw = parse_studio_project(canonical_studio_project(self.story, canonical_json(updated)))
        self.assertEqual(story, self.story)
        from adventure_studio.scumm_project import parse_document
        reopened = parse_document(raw)
        self.assertEqual(reopened.room_cues[self.index].steps, (DelayStep(3), cases, tail))
        self.assertTrue({selector, "FallbackPath", "SharedTail"} <= set(game_variable_names(reopened)))
        room = next(r for r in reopened.rooms if r.name == reopened.room_cues[self.index].room)
        text = inject_interaction_sequences(
            scummc_room_source(room), room.name, reopened.interaction_sequences, reopened.actors,
            reopened.costumes, room, reopened.sound_assets, room_cues=reopened.room_cues)
        self.assertEqual(text.count("switch (ASGameVar_PanelMode)"), 1)
        self.assertRegex(text, r"delaySeconds\(3\);\s+switch \(ASGameVar_PanelMode\) \{"
                               r"\s+case 1:\s+ASGameVar_PanelMode = 2;\s+delaySeconds\(2\);\s+break;"
                               r"\s+case 2:\s+break;\s+default:\s+ASGameVar_FallbackPath = 1;"
                               r"\s+\}\s+ASGameVar_SharedTail = 9;")

    def test_validates_nested_resources_and_cancel_context(self):
        from adventure_studio.scumm_project import SoundEffectStep, canonical_json, parse_document
        nested = CueCases("Mode", (CueCase(1, (SoundEffectStep("Missing", "start"),)),))
        cases = CueCases("OtherMode", (), (nested,))
        with self.assertRaisesRegex(ValueError, "Ton aus diesem Raum"):
            parse_document(canonical_json(self.replace_cue((cases,))))
        with self.assertRaisesRegex(ValueError, "Aktion beim Stoppen"):
            parse_document(canonical_json(self.replace_cue((cases,), cancelling=True)))


class CaseEditorTests(TestCase):
    setUp = SavedCueCasesTests.setUp
    replace_cue = SavedCueCasesTests.replace_cue
    def test_normal_editor_lists_nested_cases_preserves_actions_and_rejects_bad_edits(self):
        from adventure_studio.scumm_cue_cases import CASES_CUE_KIND
        from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
        from adventure_studio.studio_room_cue_controls import _branch_lists
        from adventure_studio.studio_sequences import _step_fields, edit_room_cue_action

        cu = self.original.room_cues[self.index]
        raw = canonical_json(self.replace_cue(()))

        def edit(raw, operation, position=None, *, cases=None, path=(), selector="Pressure"):
            return edit_room_cue_action(raw, cu.room, cu.id, "steps", operation, position,
                                        kind=CASES_CUE_KIND, target_id="var:" + selector,
                                        subtitle=cases, branch_path=path)
        raw = edit(raw, "append", cases="-2, 1, 3")
        case_steps = ((0, "case=-2"),)
        raw = edit(raw, "append", cases="8", path=case_steps)
        default = ((0, "otherwise"),)
        raw = edit_room_cue_action(raw, cu.room, cu.id, "steps", "append", kind="Warten", amount=2,
                                   branch_path=default)
        raw = edit(raw, "replace", 0, cases="3, -2, 1", selector="Other")
        parent, = parse_document(raw).room_cues[self.index].steps
        self.assertEqual(_step_fields(parent)[8], "3, -2, 1")
        choices = _branch_lists((parent,))
        self.assertEqual(list(choices), ["main", "0:case=3", "0:case=-2", "0:case=-2/0:case=8",
                                         "0:case=-2/0:otherwise", "0:case=1", "0:otherwise"])
        self.assertEqual(choices["0:otherwise"][2], (DelayStep(2),))
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            edit(raw, "replace", 0, cases="1, 3")
        with self.assertRaisesRegex(ValueError, "nur einmal"):
            edit(raw, "replace", 0, cases="1, -2, -2")
