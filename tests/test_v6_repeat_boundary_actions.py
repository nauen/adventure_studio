from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_repeat import CueRepeatAction
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from check_v6_repeat_boundary_actions import NEXT, FINISH, author_from_form, seed, verify
from station_cue_repeat_fixture import LABEL, ROOM, seed as single_seed


class RepeatBoundaryActionsTest(TestCase):
    def test_roundtrip_labelled_paths_target_the_outer_loop(self):
        _, raw, cue_id = seed()
        raw = author_from_form(raw, cue_id)
        verify(raw)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(row for row in doc.rooms if row.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        loop = text.split("ASRepeatCue: for", 1)[1]
        self.assertIn("switch (ASGameVar_WarningPasses)", loop)
        self.assertIn("if (ASCueIteration + 1 < 4) breakScript();\n", loop)
        self.assertEqual(loop.count("continue ASRepeatCue;"), 2)
        self.assertEqual(loop.count("break ASRepeatCue;"), 1)
        self.assertLess(loop.index("break ASRepeatCue;"), loop.index("ASGameVar_WarningBody ="))
        self.assertLess(loop.index("ASGameVar_WarningBody ="), loop.index("jumpToScript("))

    def test_inapplicable_contexts_reject_edits_and_never_serialize(self):
        _, raw = single_seed()
        cue_id = next(row.id for row in parse_document(raw).room_cues if row.label == LABEL)
        for option in (NEXT, FINISH):
            with self.assertRaisesRegex(ValueError, "eine Wiederholung"):
                edit_room_cue_action(raw, ROOM, cue_id, "steps", "append", kind=option)
        looping, _ = save_room_cue(raw, ROOM, cue_id, LABEL, repeat_until_stopped=True)
        looping = edit_room_cue_action(looping, ROOM, cue_id, "steps", "append", kind=NEXT)
        self.assertIn(CueRepeatAction("next"), next(cue.steps for cue in parse_document(looping).room_cues
                                                    if cue.id == cue_id))
        fixed, _ = save_room_cue(raw, ROOM, cue_id, LABEL, repetitions=4)
        with self.assertRaisesRegex(ValueError, "Beim Stoppen"):
            edit_room_cue_action(fixed, ROOM, cue_id, "on_cancel", "append", kind=FINISH)
        fixed = edit_room_cue_action(fixed, ROOM, cue_id, "steps", "append", kind=NEXT)
        with self.assertRaisesRegex(ValueError, "eine Wiederholung"):
            save_room_cue(fixed, ROOM, cue_id, LABEL, repetitions=1)
        with self.assertRaisesRegex(ValueError, "gültige Wiederholungsaktion"):
            CueRepeatAction("unknown")
