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
