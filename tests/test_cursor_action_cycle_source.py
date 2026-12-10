"""Small native input hook; it reuses independent availability and sentence dispatch."""
import unittest

from adventure_studio.scumm_verb_presentation import inject_cursor_action_cycle


SOURCE = (
    "int* invObj;\n"
    "    script main (int bootParam) {\n"
    "        VAR_MAINMENU_KEY = 319;\n"
    "        dimInt(ASVerbAvailability,256);\n"
    "    }\n"
    "    script inputHandler(int area,int cmd, int btn) {\n"
    "        int vrb,obj,objB,x;\n"
    "        // A verb was clicked\n"
    "        mouseWatch();\n"
    "        doSentence(sntcVerb,sntcObjA,0,sntcObjB);\n"
    "    }\n"
)


class CursorCycleOperandTest(unittest.TestCase):
    def test_classic_input_is_unchanged_without_wanted_cycle(self):
        self.assertEqual(inject_cursor_action_cycle(SOURCE, ()), SOURCE)

    def test_cursor_order_uses_linked_ids_and_short_circuits_only_scene_right_click(self):
        source = inject_cursor_action_cycle(SOURCE, ("LookAt", "Use", "ASCustomVerb1"), ("ASCustomVerb1",))
        self.assertIn("ASCursorActions[0] = LookAt;", source)
        self.assertIn("ASCursorActions[2] = ASCustomVerb1;", source)
        self.assertIn("ASCursorSlot = -1;", source)
        self.assertIn("if (area == 2 && btn == 2)", source)
        self.assertIn("if (!ASVerbAvailability[vrb])", source)
        self.assertIn("if (area == 2 && btn == 1 && ASCursorSlot >= 0 && !sntcPrepo)", source)
        self.assertIn("doSentence(sntcVerb,sntcObjA,0,sntcObjB);", source)

    def test_one_verb_all_disabled_and_unknown_ids_need_no_artificial_workaround(self):
        source = inject_cursor_action_cycle(SOURCE, ("Open",))
        self.assertIn("for(x = 0; x < 1; x++)", source)
        self.assertIn("ASCursorSlot = -1;\n            resetSntc(0);", source)
        for named in (("Open", "Open"), ("NoSuchAction",), ("ASCustomVerb8",)):
            with self.subTest(named=named), self.assertRaisesRegex(ValueError, "Spielaktion"):
                inject_cursor_action_cycle(SOURCE, named)
        with self.assertRaisesRegex(ValueError, "Verfügbarkeit"):
            inject_cursor_action_cycle(SOURCE.replace("dimInt(ASVerbAvailability,256);", ""), ("Open",))
