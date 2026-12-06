from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_native_timeline import project_timeline, resolve_timeline_cue
from station_st06_visible_track_contract import EXPECTED

IDENTITY = "Airlock|EvacuationPanel|Push|var:AirlockOpened|1|==|and|var:EvacuationReady|==|0"


class TimelineProjectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.document = parse_document(raw)

    def test_exact_native_order_and_card_types(self):
        view = project_timeline(self.document, IDENTITY)
        actual = tuple((v.source_index, v.lane, v.step_type) for v in view.cues)
        self.assertEqual(actual, EXPECTED)
        self.assertTrue(view.skippable)
        self.assertEqual(view.cues[7].title, "Kamera zu X=480")
        self.assertEqual(view.cues[11].explicit_seconds, 6)
        self.assertIsNone(view.cues[8].explicit_seconds)

    def test_filter_keeps_original_indices_waits_and_results(self):
        full = project_timeline(self.document, IDENTITY)
        camera = project_timeline(self.document, IDENTITY, lanes=("camera",))
        self.assertEqual(camera.cues, tuple(v for v in full.cues if v.lane in ("camera", "sync", "result")))
        pan = next(v for v in camera.cues if v.source_index == 7)
        self.assertEqual(resolve_timeline_cue(self.document, IDENTITY, pan.token), 7)

    def test_stale_selection_cannot_target_a_different_step(self):
        view = project_timeline(self.document, IDENTITY)
        cue = view.cues[7]
        changes = []
        for seq in self.document.interaction_sequences:
            if (seq.room, seq.hotspot_id, seq.verb) == ("Airlock", "EvacuationPanel", "Push"):
                steps = list(seq.steps)
                steps[6], steps[7] = steps[7], steps[6]
                seq = replace(seq, steps=tuple(steps))
            changes.append(seq)
        reordered = replace(self.document, interaction_sequences=tuple(changes))
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(reordered, IDENTITY, cue.token)
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(self.document, "Service|AlarmPanel|Push", cue.token)

    def test_other_sequences_do_not_invalidate_selection(self):
        view = project_timeline(self.document, IDENTITY)
        only_one = replace(self.document, interaction_sequences=tuple(
            seq for seq in self.document.interaction_sequences
            if (seq.room, seq.hotspot_id, seq.verb) == ("Airlock", "EvacuationPanel", "Push")))
        self.assertEqual(project_timeline(only_one, IDENTITY), view)
        self.assertEqual(resolve_timeline_cue(only_one, IDENTITY, view.cues[7].token), 7)

    def test_every_visible_card_targets_the_same_regular_step_form(self):
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_native_timeline import timeline_markup
        from adventure_studio.studio_sequences import sequence_step_fields

        view = project_timeline(self.document, IDENTITY)
        raw = canonical_json(self.document)
        markup = timeline_markup(raw, IDENTITY)
        for label in ("Kamera", "Figur", "Ton", "Wartepunkte", "Ergebnis"):
            self.assertIn(label, markup)
        self.assertIn("6&nbsp;s", markup)
        self.assertNotIn("480&nbsp;s", markup)
        self.assertIn("Auf Kamera warten", markup)
        self.assertEqual(markup.count('type="button"'), len(view.cues))
        for index, kind in ((1, "Sound starten"), (3, "Actor laufen lassen"), (7, "Kamera schwenken"), (11, "Warten")):
            token = view.cues[index].token
            self.assertIn(f'data-cue="{token}"', markup)
            number = resolve_timeline_cue(self.document, IDENTITY, token)
            self.assertEqual(sequence_step_fields(raw, IDENTITY, number)[0], kind)
        self.assertNotIn('type="button"', timeline_markup(raw, "fehlend"))

    def test_direct_camera_cut_stays_a_cut_when_edited_in_camera_lane(self):
        from adventure_studio.scumm_project import SetCameraStep, canonical_json
        from adventure_studio.studio_sequences import replace_sequence_step

        sequence = next(seq for seq in self.document.interaction_sequences
                        if (seq.room, seq.hotspot_id, seq.verb) == ("Airlock", "EvacuationPanel", "Push"))
        steps = list(sequence.steps)
        steps[7] = SetCameraStep(480)
        doc = replace(self.document, interaction_sequences=tuple(
            replace(seq, steps=tuple(steps)) if seq is sequence else seq
            for seq in self.document.interaction_sequences))
        view = project_timeline(doc, IDENTITY, lanes=("camera",))
        card = next(cue for cue in view.cues if cue.source_index == 7)
        self.assertEqual((card.lane, card.step_type, card.title), ("camera", "SetCameraStep", "Kamera direkt zu X=480"))
        number = resolve_timeline_cue(doc, IDENTITY, card.token)
        new_doc = parse_document(replace_sequence_step(
            canonical_json(doc), IDENTITY, number, "Kamera direkt setzen", None, None, None, 1, x=472))
        new_view = project_timeline(new_doc, IDENTITY, lanes=("camera",))
        new_card = next(cue for cue in new_view.cues if cue.source_index == 7)
        self.assertEqual((new_card.step_type, new_card.title), ("SetCameraStep", "Kamera direkt zu X=472"))
