"""Existing game-action presentation must work for authored actions too."""
from unittest import TestCase

from adventure_studio.scumm_custom_verbs import CustomVerb, install_custom_verbs
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND
from adventure_studio.studio_sequences import (
    append_sequence_step, remove_custom_verb, save_custom_verb, sequence_step_fields, sequence_steps,
)
from station_live_state_notice_scenario import PANEL, ROOM, seed


class CustomActionAvailability(TestCase):
    def test_author_action_can_be_hidden_disabled_and_reenabled(self):
        _, raw = seed()
        raw, verb = save_custom_verb(raw, None, "Scannen", 10, 192, ord("z"))
        for trigger, mode in (("Open", "hidden"), ("Close", "disabled"), ("Pull", "available")):
            raw = append_sequence_step(raw, ROOM, PANEL, trigger, VERB_PRESENTATION_KIND,
                                       None, None, "verb:" + verb, mode)
            fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|{trigger}", 1)
            self.assertEqual((fields[3], fields[4]), ("verb:" + verb, mode))
            self.assertTrue(sequence_steps(raw, f"{ROOM}|{PANEL}|{trigger}")[1].startswith("Spielverb Scannen:"))
        self.assertEqual(len(parse_document(raw).custom_verbs), 1)
        with self.assertRaises(ValueError):
            remove_custom_verb(raw, verb)

    def test_global_redraw_preserves_own_actions_hidden_and_disabled_modes(self):
        original = ("        setCurrentVerb(invUp);\n"
                    "        undim(vrb);\n"
                    "        if(isAnyOf(cmd,[Close, TalkTo, Pull ])) {\n"
                    "            resetSntc(cmd);\n")
        verb = CustomVerb("ASCustomVerb0", "Scannen", 10, 192, ord("z"))
        source, _ = install_custom_verbs(original, "", (verb,), track_availability=True)
        self.assertIn(f"if(!(show) || ASVerbAvailability[{verb.id}] == 2) setVerbOff();", source)
        self.assertIn(f"else if(ASVerbAvailability[{verb.id}] == 1) verbDim();", source)
        self.assertIn(f"Pull ]) || cmd == {verb.id})", source)
