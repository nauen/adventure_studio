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

    def test_edit_visible_shots_and_holds_keeps_order_and_rejects_stale_card(self):
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_native_timeline import edit_timeline_value

        camera = project_timeline(self.document, IDENTITY, lanes=("camera",))
        shot = next(cue for cue in camera.cues if cue.source_index == 7)
        hold = next(cue for cue in camera.cues if cue.source_index == 11)
        raw = canonical_json(self.document)
        changed = edit_timeline_value(raw, IDENTITY, shot.token, 472)
        changed_document = parse_document(changed)
        new = project_timeline(changed_document, IDENTITY, lanes=("camera",))
        self.assertEqual(next(cue.title for cue in new.cues if cue.source_index == 7), "Kamera zu X=472")
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            edit_timeline_value(changed, IDENTITY, hold.token, 9)
        hold = next(cue for cue in new.cues if cue.source_index == 11)
        final = project_timeline(parse_document(edit_timeline_value(changed, IDENTITY, hold.token, 9)), IDENTITY)
        original = project_timeline(self.document, IDENTITY)
        self.assertEqual([(cue.source_index, cue.step_type) for cue in final.cues],
                         [(cue.source_index, cue.step_type) for cue in original.cues])
        self.assertEqual([i for i, (new, old) in enumerate(zip(final.cues, original.cues))
                          if new.title != old.title], [7, 11])
        self.assertEqual(final.cues[11].explicit_seconds, 9)
        motor_wait = original.cues[8]
        with self.assertRaisesRegex(ValueError, "Zielwert"):
            edit_timeline_value(raw, IDENTITY, motor_wait.token, 7)
        for value in (True, 1.5, 640):
            with self.subTest(value=value), self.assertRaises(ValueError):
                edit_timeline_value(raw, IDENTITY, shot.token, value)

    def test_timeline_view_exposes_named_lanes_and_real_edit_values(self):
        from adventure_studio.studio_native_timeline import timeline_view
        from adventure_studio.scumm_project import canonical_json

        raw = canonical_json(self.document)
        markup, fields = timeline_view(raw, IDENTITY)
        for label in ("Kamera", "Figur", "Ton", "Wartepunkte", "Ergebnis"):
            self.assertIn(label, markup)
        self.assertIn("6&nbsp;s", markup)
        self.assertNotIn("480&nbsp;s", markup)
        self.assertIn("Auf Kamera warten", markup)
        by_kind = {value: label for label, _, value in fields}
        self.assertIn("X=480", by_kind[480])
        self.assertIn("6 s", by_kind[6])
        self.assertTrue(all(token for _, token, _ in fields))
        self.assertEqual(timeline_view(raw, "fehlend")[1], [])

    def test_direct_camera_cut_stays_a_cut_when_edited_in_camera_lane(self):
        from adventure_studio.scumm_project import SetCameraStep, canonical_json
        from adventure_studio.studio_native_timeline import edit_timeline_value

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
        new_doc = parse_document(edit_timeline_value(canonical_json(doc), IDENTITY, card.token, 472))
        new_view = project_timeline(new_doc, IDENTITY, lanes=("camera",))
        new_card = next(cue for cue in new_view.cues if cue.source_index == 7)
        self.assertEqual((new_card.step_type, new_card.title), ("SetCameraStep", "Kamera direkt zu X=472"))
