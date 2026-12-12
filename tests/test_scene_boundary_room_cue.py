"""One authored game-wide routine uses the classic beginning or end of a scene."""
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import save_room_cue
from test_global_puzzle_routine import authored_diagnosis


class SceneBoundaryRoomCueTest(unittest.TestCase):
    def test_normal_trigger_roundtrips_with_no_change_for_manual_start(self):
        story, native, key = authored_diagnosis()
        for boundary in ("start", "end"):
            changed, saved = save_room_cue(native, "Service", key, "Szenenreaktion",
                                           scene_boundary_trigger=boundary)
            self.assertEqual(key, saved)
            _, reopened = parse_studio_project(canonical_studio_project(story, changed))
            cue, = parse_document(reopened).room_cues
            self.assertEqual(cue.scene_boundary_trigger, boundary)
            manual, _ = save_room_cue(reopened, "Service", key, "Szenenreaktion",
                                      scene_boundary_trigger="")
            self.assertNotIn('"scene_boundary_trigger"', manual)

    def test_other_automatic_triggers_and_room_scope_do_not_overlap(self):
        _, native, key = authored_diagnosis()
        with self.assertRaisesRegex(ValueError, "spielweit"):
            save_room_cue(native, "Service", None, "Lokale Reaktion", scene_boundary_trigger="end")
        with self.assertRaisesRegex(ValueError, "Start"):
            save_room_cue(native, "Service", key, "Szenenreaktion",
                          scene_boundary_trigger="start", start_on_game=True)

    def test_native_preserves_original_hooks_including_authored_cursor_control(self):
        from adventure_studio.scumm_bootstrap import (
            inject_authored_scene_control_hooks, inject_scene_boundary_cues,
        )

        source = """room ResRoom {
    script cutsceneStart(int type) {
        hideCursor();
    }
    script cutsceneEnd(int type) {
        showCursor();
    }
    script main (int bootParam) {
        VAR_CUTSCENE_START_SCRIPT = cutsceneStart;
        VAR_CUTSCENE_END_SCRIPT = cutsceneEnd;
    }
}
"""
        guarded = inject_authored_scene_control_hooks(source)
        self.assertEqual(inject_scene_boundary_cues(guarded, (), ()), guarded)
        before = ("Service::ASGlobalCue_GameCue1", ("ASGameVar_Chronology",), 0)
        after = ("Service::ASGlobalCue_GameCue2", (), 1)
        result = inject_scene_boundary_cues(guarded, (before,), (after,))
        self.assertIn("VAR_CUTSCENE_START_SCRIPT = ASSceneStart;", result)
        self.assertIn("VAR_CUTSCENE_END_SCRIPT = ASSceneEnd;", result)
        self.assertEqual(result.count("if(type == -1) return;"), 2)
        self.assertLess(result.index("cutsceneStart(type);"),
                        result.index("Service::ASGlobalCue_GameCue1(ASGameVar_Chronology);"))
        self.assertLess(result.index("cutsceneEnd(type);"),
                        result.index("startScript(1,Service::ASGlobalCue_GameCue2,[]);"))
        self.assertNotIn("ASSceneEnd", inject_scene_boundary_cues(source, (before,), ()))
