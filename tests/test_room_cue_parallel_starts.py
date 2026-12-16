"""One independently triggered cue keeps its own inputs in all native callers."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_game_start_cues, inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from test_native_object_script_running import source_fixture


class RoomCueParallelStarts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw = source_fixture()

    def test_selected_cue_uses_exact_native_flags_without_guarding_parallel_starts(self):
        for continues in (False, True):
            with self.subTest(continues=continues):
                raw, cue_id = save_room_cue(self.raw, "Service", None, "Wartungsabfrage",
                                            allow_parallel_starts=True, continue_during_scene=continues)
                raw = edit_room_cue_action(raw, "Service", cue_id, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                                           source="var:ProbeInput", target_id="var:ProbeResult")
                for verb in ("Open", "Pull"):
                    raw = append_sequence_step(raw, "Service", "StatusPanel", verb, ROOM_CUE_START,
                                               None, None, cue_id, None)
                raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", ROOM_CUE_STOP,
                                           None, None, cue_id, None)
                _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
                self.assertEqual(raw, reopened)
                d = parse_document(reopened)
                cue, = d.room_cues
                self.assertEqual(cue.native_start_flags, 3 if continues else 2)
                room = next(r for r in d.rooms if r.name == "Service")
                src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                  d.interaction_sequences, d.actors, d.costumes, room,
                                                  d.sound_assets, room_cues=d.room_cues)
                self.assertEqual(src.count(f"startScript({cue.native_start_flags},ASRoomCue0,[ASGameVar_ProbeInput]);"), 2)
                self.assertNotIn("!isScriptRunning(ASRoomCue0)", src)
                self.assertEqual(src.split("local script exit()", 1)[0].count("stopScript(ASRoomCue0);"), 1)
                self.assertEqual(src.split("local script exit()", 1)[1].count("stopScript(ASRoomCue0);"), 1)
                boot = inject_game_start_cues("startRoom(Service);", "Service",
                                              (("Service::ASGlobalCue_Ready", (), cue.native_start_flags),))
                self.assertIn(f"startScript({cue.native_start_flags},Service::ASGlobalCue_Ready,[]);", boot)
                off, _ = save_room_cue(reopened, "Service", cue_id, "Wartungsabfrage",
                                       allow_parallel_starts=False)
                self.assertNotIn('"allow_parallel_starts":', off)
