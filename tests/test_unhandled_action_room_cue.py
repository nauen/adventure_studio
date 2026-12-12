"""One authored game-wide reaction can replace unused English defaults."""
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis


class UnhandledActionRoomCueTest(unittest.TestCase):
    def test_normal_trigger_roundtrips_and_keeps_cue_identity(self):
        story, native, key = authored_diagnosis()
        next_raw, kept = save_room_cue(native, "Service", key, "Spielreaktion",
                                      start_on_unhandled_action=True)
        self.assertEqual(key, kept)
        _, reopened = parse_studio_project(canonical_studio_project(story, next_raw))
        cue, = parse_document(reopened).room_cues
        self.assertTrue(cue.start_on_unhandled_action)
        plain, _ = save_room_cue(reopened, "Service", key, "Spielreaktion",
                                 start_on_unhandled_action=False)
        self.assertNotIn('"start_on_unhandled_action"', plain)

    def test_automatic_trigger_is_exclusive_and_gamewide(self):
        _, native, key = authored_diagnosis()
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Lokale Reaktion", start_on_unhandled_action=True)
        with self.assertRaisesRegex(ValueError, "Start"):
            save_room_cue(native, "Service", key, "Spielreaktion",
                          start_on_unhandled_action=True, start_on_game=True)

    def test_native_fallback_only_and_existing_open_or_close_kept(self):
        from adventure_studio.scumm_bootstrap import inject_unhandled_action_cues

        source = ("    script defaultAction(int vrb, int objA, int objB) {\n"
                  "        switch(vrb) {\n"
                  "        case WalkTo:\n"
                  "            return;\n"
                  "        }\n")
        self.assertEqual(inject_unhandled_action_cues(source, ()), source)
        result = inject_unhandled_action_cues(source, (
            ("Service::ASGlobalCue_GameCue1", ("ASGameVar_Response",), 0),
        ))
        self.assertIn("vrb != WalkTo && vrb != PickUp", result)
        self.assertIn("!((vrb == Open || vrb == Close) && objA > 0xF && objA is Openable)", result)
        self.assertLess(result.index("Service::ASGlobalCue_GameCue1(ASGameVar_Response);"),
                        result.index("switch(vrb)"))
        self.assertIn("return;\n        }\n        switch(vrb)", result)
        with self.assertRaisesRegex(ValueError, "fallback"):
            inject_unhandled_action_cues("", (("Service::ASGlobalCue_GameCue1", (), 0),))
