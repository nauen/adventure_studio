"""Build the real Station 7 cutscene and preserve its native skip outcome."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import PanCameraStep, parse_document
from adventure_studio.studio_cinematics import TimelineCue, timeline_cues
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, replace_sequence_step, sequence_choices
from examples.build_station import EXAMPLE, author_project


def prepare():
    with TemporaryDirectory() as work:
        return parse_studio_project(author_project(EXAMPLE.read_text(encoding="utf-8"), Path(work)))


def evacuation(document):
    return next(s for s in document.interaction_sequences if s.hotspot_id == "EvacuationPanel")


class StudioCinematicTests(unittest.TestCase):
    def test_existing_evacuation_has_ordered_tracks_and_real_waits(self):
        _, raw = prepare()
        sequence = evacuation(parse_document(raw))
        cues = timeline_cues(sequence)
        self.assertEqual([cue.index for cue in cues], list(range(len(sequence.steps))))
        self.assertEqual(set(cue.track for cue in cues), {"Kamera", "Figuren", "Ton", "Ablauf", "Spielzustand"})
        self.assertEqual(cues[1:9], (
            TimelineCue(1, "Ton", False), TimelineCue(2, "Kamera", False),
            TimelineCue(3, "Figuren", False), TimelineCue(4, "Ablauf", True),
            TimelineCue(5, "Ton", False), TimelineCue(6, "Figuren", True),
            TimelineCue(7, "Kamera", False), TimelineCue(8, "Kamera", True),
        ))
        self.assertEqual(cues[-1].track, "Spielzustand")
        self.assertTrue(sequence.skippable)

    def test_camera_cue_edit_reopens_and_keeps_native_override_commit(self):
        story, raw = prepare()
        original = parse_document(raw)
        sequence = evacuation(original)
        self.assertEqual(sequence.steps[7], PanCameraStep(480))
        _, identity = next((label, key) for label, key in sequence_choices(raw)
                           if key.startswith("Airlock|EvacuationPanel|Push|"))
        cue = timeline_cues(sequence)[7]
        updated = replace_sequence_step(raw, identity, cue.index, "Kamera schwenken",
                                        None, None, None, None, x=464)
        edited_story, edited = parse_studio_project(canonical_studio_project(story, updated))
        self.assertEqual(edited_story, story)
        result = parse_document(compose_story_project(edited_story, edited))
        expected = replace(sequence, steps=(*sequence.steps[:7], PanCameraStep(464), *sequence.steps[8:]))
        self.assertEqual(result.interaction_sequences,
                         tuple(expected if item == sequence else item for item in original.interaction_sequences))
        room = next(r for r in result.rooms if r.name == "Airlock")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, result.interaction_sequences,
                                              result.actors, result.costumes, room, result.sound_assets)
        case = source.split("object EvacuationPanel {", 1)[1].split("case Push:", 1)[1]
        normal, skipped = case.split("} override {", 1)
        self.assertIn("panCameraTo(464);", normal)
        self.assertNotIn("panCameraTo(464);", skipped)
        for action in ("ASGameVar_EvacuationReady = 1;", "setObjectState(EvacuationPanel,0);",
                       "panCameraTo(160);", "stopMusic();", "stopSound(EvacuationSignal);"):
            self.assertIn(action, normal)
            self.assertIn(action, skipped)
