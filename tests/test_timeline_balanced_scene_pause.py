"""Held Phase 3: a timeline edit cannot silently remove authored timer protection."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_native_timeline import project_timeline, resolve_timeline_cue
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    replace_sequence_step, sequence_scene_input_context, set_sequence_scene_input,
)
from gradio_browser_v6_balanced_scene_pause import fixture
from test_studio_native_timeline_projection import IDENTITY


class TimelineSceneProtection(unittest.TestCase):
    def test_existing_timeline_camera_edit_keeps_the_pause_on_its_variant(self):
        story, raw = fixture()
        initial = parse_document(raw)
        camera = next(c for c in project_timeline(initial, IDENTITY).cues if c.title=="Kamera zu X=480")
        bind = sequence_scene_input_context(raw, IDENTITY)
        paused = set_sequence_scene_input(raw, IDENTITY, False, False, bind, pause_background=True)
        same_story, mobile = parse_studio_project(canonical_studio_project(story, paused))
        self.assertEqual(story, same_story)
        selected = resolve_timeline_cue(parse_document(mobile), IDENTITY, camera.token)
        edited = replace_sequence_step(mobile, IDENTITY, selected, "Kamera schwenken", None, None, None, 1, 472)
        _, reopened = parse_studio_project(canonical_studio_project(story, edited))
        d = parse_document(reopened)
        self.assertIn("Kamera zu X=472",[c.title for c in project_timeline(d, IDENTITY).cues])
        self.assertEqual(sequence_scene_input_context(reopened, IDENTITY)[-3:], (True,False,False))
        airlock = next(r for r in d.rooms if r.name=="Airlock")
        source = inject_interaction_sequences(scummc_room_source(airlock), airlock.name,
                                               d.interaction_sequences,d.actors,d.costumes,airlock,
                                               d.sound_assets,inventory_rooms=d.rooms)
        begin, cue, end = (source.index(s) for s in ("freezeUnfreeze(1);","panCameraTo(472);","freezeUnfreeze(0);"))
        self.assertLess(begin,cue)
        self.assertLess(cue,end)
        self.assertEqual((source.count("freezeUnfreeze(1);"),source.count("freezeUnfreeze(0);")),(1,1))


if __name__=="__main__":
    unittest.main()
