from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_repeat import _check_script_edges
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from check_v6_state_driven_repeat import FINISH, LABEL, ROOM, SKIP, seed, verify


class StateDrivenRepeatTests(TestCase):
    def test_regular_exit_is_required_for_handoff_and_roundtrips_with_nested_skip(self):
        _, raw, cue, following = seed()
        raw, _ = save_room_cue(raw, ROOM, cue, LABEL, repeat_until_stopped=True)
        with self.assertRaisesRegex(ValueError, "Wiederholung beenden"):
            save_room_cue(raw, ROOM, cue, LABEL, handoff_to=following)
        for index, kind in ((0, FINISH), (3, SKIP)):
            raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind,
                                       branch_path=((index, "when_true"),))
        raw, _ = save_room_cue(raw, ROOM, cue, LABEL, handoff_to=following)
        verify(raw)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(room for room in doc.rooms if room.name == ROOM)
        text = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            room_cues=doc.room_cues)
        loop = text.split("ASRepeatCue: while (1)", 1)[1]
        self.assertLess(loop.index("break ASRepeatCue;"), loop.index("ASGameVar_WarningPasses"))
        self.assertRegex(loop, r"breakScript\(\);\s+continue ASRepeatCue;")
        self.assertLess(loop.index("continue ASRepeatCue;"), loop.index("jumpToScript("))
        with self.assertRaisesRegex(ValueError, "Schleife"):
            save_room_cue(raw, ROOM, following, "Wartungsanzeige aktualisieren", handoff_to=cue)

    def test_compiled_check_rejects_bad_or_wrapped_loop_jumps_before_handoff(self):
        def loop(length, shift=0):
            word = lambda value: (value & 65535).to_bytes(2, "little")
            end = 5 + length + 4
            suffix = b"\x00\x00\x01\x00\x00\x00\x00\xd5\x66"
            return b"\x00\x01\x5d" + word(end - 5 + shift) + b"\x6c" * length + b"\x6c\x73" + word(-end) + suffix
        self.assertTrue(_check_script_edges(loop(600), 0, None, True))
        self.assertFalse(_check_script_edges(loop(600), 0, None))
        with self.assertRaisesRegex(ValueError, "Sprungziele"):
            _check_script_edges(loop(600, 1), 0, None, True)
        with self.assertRaisesRegex(ValueError, "zu lang"):
            _check_script_edges(loop(65536 + 600), 0, None, True)
