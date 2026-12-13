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

    def test_verb_specific_fallback_precedes_generic_and_can_leave_upstream_unchanged(self):
        from adventure_studio.scumm_bootstrap import inject_unhandled_action_cues

        source = ("    script defaultAction(int vrb, int objA, int objB) {\n"
                  "        switch(vrb) {\n        case WalkTo:\n            return;\n        }\n")
        open_cue = ("Service::ASGlobalCue_OpenFallback", (), 0)
        custom_cue = ("Service::ASGlobalCue_CustomFallback", (), 0)
        general = ("Service::ASGlobalCue_GenericFallback", (), 0)
        only = inject_unhandled_action_cues(source, (), filtered_cues=(("Open", *open_cue),))
        self.assertIn("if(vrb == Open) {", only)
        self.assertIn("                return;\n            }\n        }\n        switch(vrb)", only)
        self.assertIn("!((vrb == Open || vrb == Close) && objA > 0xF && objA is Openable)", only)
        mixed = inject_unhandled_action_cues(source, (general,), filtered_cues=(
            ("Open", *open_cue), ("ASCustomVerb0", *custom_cue),
        ))
        self.assertLess(mixed.index(open_cue[0]), mixed.index(general[0]))
        self.assertIn("if(vrb == ASCustomVerb0)", mixed)
        self.assertEqual(mixed.count(general[0] + "();"), 1)
        for verb in ("WalkTo", "PickUp", "ASCustomVerb0 || 1", None):
            with self.assertRaisesRegex(ValueError, "Spielverb"):
                inject_unhandled_action_cues(source, (), filtered_cues=((verb, *open_cue),))

    def test_selected_feedback_verb_survives_reload_and_can_be_cleared(self):
        story, native, key = authored_diagnosis()
        chosen, kept = save_room_cue(native, "Service", key, "Spielreaktion",
                                     start_on_unhandled_action=True, unhandled_action_verb="Open")
        self.assertEqual(kept, key)
        _, reopened = parse_studio_project(canonical_studio_project(story, chosen))
        cue, = parse_document(reopened).room_cues
        self.assertEqual(cue.unhandled_action_verb, "Open")
        generic, _ = save_room_cue(reopened, "Service", key, "Spielreaktion", unhandled_action_verb="")
        self.assertNotIn('"unhandled_action_verb"', generic)
        disabled, _ = save_room_cue(reopened, "Service", key, "Spielreaktion", start_on_unhandled_action=False)
        self.assertNotIn('"unhandled_action_verb"', disabled)
        for verb in ("PickUp", "WalkTo", "ASCustomVerb99999"):
            with self.assertRaisesRegex(ValueError, "Spielverb"):
                save_room_cue(reopened, "Service", key, "Spielreaktion", unhandled_action_verb=verb)
        with self.assertRaisesRegex(ValueError, "Spielverb"):
            save_room_cue(native, "Service", key, "Spielreaktion", unhandled_action_verb="Open")

    def test_existing_custom_verb_can_be_selected_but_not_silently_removed(self):
        from adventure_studio.studio_sequences import remove_custom_verb, save_custom_verb

        _, native, key = authored_diagnosis()
        native, verb = save_custom_verb(native, None, "Prüfen", 12, 160)
        raw, _ = save_room_cue(native, "Service", key, "Spielreaktion",
                               start_on_unhandled_action=True, unhandled_action_verb=verb)
        self.assertEqual(parse_document(raw).room_cues[0].unhandled_action_verb, verb)
        with self.assertRaisesRegex(ValueError, "Rückmeldung"):
            remove_custom_verb(raw, verb)
        cleared, _ = save_room_cue(raw, "Service", key, "Spielreaktion", unhandled_action_verb="")
        self.assertEqual(parse_document(remove_custom_verb(cleared, verb)).custom_verbs, ())
