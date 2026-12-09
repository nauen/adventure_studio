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

    def test_position_result_stays_visible_when_filtering_and_editing_camera(self):
        from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, SAVED_ACTOR_POSITION_KIND, WALK_TO_SAVED_POSITION_KIND, canonical_json
        from adventure_studio.studio_sequences import append_selected_sequence_step, replace_sequence_step

        raw = append_selected_sequence_step(canonical_json(self.document), IDENTITY, ROOM_POSITION_VALUE_KIND,
                                            "actor:x:SpeakerPilot", None, "var:PositionAtEnd", None)
        raw = append_selected_sequence_step(raw, IDENTITY, SAVED_ACTOR_POSITION_KIND,
                                            "SpeakerPilot", "var:PositionAtEndY", "var:PositionAtEnd", None)
        raw = append_selected_sequence_step(raw, IDENTITY, WALK_TO_SAVED_POSITION_KIND,
                                            "SpeakerPilot", "var:PositionAtEndY", "var:PositionAtEnd", None)
        before = parse_document(raw)
        visible = project_timeline(before, IDENTITY, lanes=("camera",))
        result = next(c for c in visible.cues if c.step_type == "SampleRoomPositionStep")
        self.assertEqual(result.lane, "result")
        self.assertIn("X-Position", result.title)
        motion = [c for c in project_timeline(before, IDENTITY, lanes=("actor",)).cues
                  if c.step_type == "SavedActorPositionStep"]
        self.assertEqual([c.lane for c in motion], ["actor", "actor"])
        self.assertIn("setzen", motion[0].title)
        self.assertIn("laufen lassen", motion[1].title)
        self.assertTrue(all(c not in visible.cues for c in motion))
        camera = next(c for c in visible.cues if c.title == "Kamera zu X=480")
        edited = replace_sequence_step(raw, IDENTITY, resolve_timeline_cue(before, IDENTITY, camera.token),
                                       "Kamera schwenken", None, None, None, 1, 472)
        after = project_timeline(parse_document(edited), IDENTITY, lanes=("camera",))
        self.assertIn("Kamera zu X=472", [c.title for c in after.cues])
        pinned = next(c for c in after.cues if c.step_type == result.step_type)
        self.assertEqual((pinned.source_index, pinned.title), (result.source_index, result.title))
        from adventure_studio.studio_sequences import sequence_step_fields
        for card, kind in zip(motion, (SAVED_ACTOR_POSITION_KIND, WALK_TO_SAVED_POSITION_KIND)):
            self.assertEqual(sequence_step_fields(edited, IDENTITY, card.source_index)[:4],
                             (kind, "SpeakerPilot", "var:PositionAtEndY", "var:PositionAtEnd"))

    def test_exact_native_order_and_card_types(self):
        view = project_timeline(self.document, IDENTITY)
        actual = tuple((v.source_index, v.lane, v.step_type) for v in view.cues)
        self.assertEqual(actual, EXPECTED)
        self.assertTrue(view.skippable)
        self.assertEqual(view.cues[7].title, "Kamera zu X=480")
        self.assertEqual(view.cues[11].explicit_seconds, 6)
        self.assertIsNone(view.cues[8].explicit_seconds)

    def test_timing_and_named_motion_keep_their_own_lanes(self):
        from adventure_studio.scumm_music_loop import MusicPositionStep
        from adventure_studio.scumm_project import DelayStep, RoomCue, RoomCueStep, WaitAnimationMarkerStep
        from adventure_studio.scumm_walk_target import WalkActorTargetStep

        sequence = next(seq for seq in self.document.interaction_sequences
                        if (seq.room, seq.hotspot_id, seq.verb) == ("Airlock", "EvacuationPanel", "Push"))
        steps = (MusicPositionStep("jump", 4), WaitAnimationMarkerStep("Pilot", 2, 9),
                 MusicPositionStep("wait", 15), RoomCueStep("Warning", "wait", 5),
                 WalkActorTargetStep("Pilot", "object", "EvacuationPanel"), DelayStep(2))
        doc = replace(self.document, interaction_sequences=(replace(sequence, steps=steps),),
                      room_cues=(RoomCue("Airlock", "Warning", "Warnsignal", (DelayStep(1),)),))
        visible = project_timeline(doc, IDENTITY)
        self.assertEqual([x.lane for x in visible.cues], ["audio", "sync", "sync", "sync", "actor", "sync"])
        self.assertEqual([x.explicit_seconds for x in visible.cues], [None, None, None, None, None, 2])
        self.assertIn("Warnsignal", visible.cues[3].title)
        self.assertIn("höchstens 5 s", visible.cues[3].title)
        audio = project_timeline(doc, IDENTITY, lanes=("audio",))
        self.assertEqual([x.source_index for x in audio.cues], [0, 1, 2, 3, 5])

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

    def test_identical_cards_in_two_variants_cannot_be_interchanged(self):
        from adventure_studio.studio_sequences import _identity

        original = next(seq for seq in self.document.interaction_sequences
                        if _identity(seq) == IDENTITY)
        other = replace(original, condition_second_value=1)
        doc = replace(self.document, interaction_sequences=(original, other))
        selected = project_timeline(doc, IDENTITY).cues[7]
        alternate = project_timeline(doc, _identity(other)).cues[7]
        self.assertEqual((selected.source_index, selected.title), (alternate.source_index, alternate.title))
        self.assertNotEqual(selected.token, alternate.token)
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(doc, _identity(other), selected.token)
        self.assertEqual(resolve_timeline_cue(doc, IDENTITY, selected.token), 7)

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

    def test_saved_camera_cue_selects_regular_value_field_without_changing_neighbouring_cards(self):
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_sequences import (CAMERA_SAVED_POSITION_KIND, CAMERA_SAVED_PAN_KIND, append_selected_sequence_step,
                                                       replace_sequence_step, sequence_step_fields)

        for kind, step_type, title in (
            (CAMERA_SAVED_POSITION_KIND, "SetCameraStep", "Kamera direkt zu gemerktem X: "),
            (CAMERA_SAVED_PAN_KIND, "PanCameraStep", "Kamera zu gemerktem X schwenken: "),
        ):
            with self.subTest(kind=kind):
                raw = canonical_json(self.document)
                for name in ("LeadFocus", "ExitFocus"):
                    raw = append_selected_sequence_step(raw, IDENTITY, kind,
                                                        None, None, "var:" + name, None)
                before = parse_document(raw)
                camera = project_timeline(before, IDENTITY, lanes=("camera",))
                first = next(c for c in camera.cues if c.title == title + "LeadFocus")
                second = next(c for c in camera.cues if c.title == title + "ExitFocus")
                self.assertEqual((first.lane, second.lane), ("camera", "camera"))
                self.assertEqual((first.step_type, second.step_type), (step_type, step_type))
                index = resolve_timeline_cue(before, IDENTITY, first.token)
                self.assertEqual(sequence_step_fields(raw, IDENTITY, index)[:4],
                                 (kind, None, None, "var:LeadFocus"))

                edited = replace_sequence_step(raw, IDENTITY, index, kind,
                                               None, None, "var:WindowFocus", None)
                after = parse_document(edited)
                old_seq = next(s for s in before.interaction_sequences if s.hotspot_id == "EvacuationPanel")
                new_seq = next(s for s in after.interaction_sequences if s.hotspot_id == "EvacuationPanel")
                self.assertEqual(old_seq.steps[:index] + old_seq.steps[index + 1:],
                                 new_seq.steps[:index] + new_seq.steps[index + 1:])
                self.assertEqual(new_seq.steps[index].x, "WindowFocus")
                self.assertEqual(new_seq.steps[second.source_index].x, "ExitFocus")
                self.assertEqual(sequence_step_fields(edited, IDENTITY, index)[:4],
                                 (kind, None, None, "var:WindowFocus"))
                with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
                    resolve_timeline_cue(after, IDENTITY, first.token)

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

    def test_distance_result_keeps_its_inputs_across_a_saved_camera_card_edit(self):
        from adventure_studio.scumm_project import ROOM_POINT_DISTANCE_KIND, canonical_json
        from adventure_studio.studio_sequences import (CAMERA_SAVED_PAN_KIND, append_selected_sequence_step,
                                                       replace_sequence_step, sequence_step_fields, _identity)

        identity = IDENTITY
        raw = canonical_json(self.document)
        raw = append_selected_sequence_step(raw, identity, CAMERA_SAVED_PAN_KIND, None, None, "var:Lead", None)
        raw = append_selected_sequence_step(raw, identity, ROOM_POINT_DISTANCE_KIND,
                                            "var:RecordedX", "var:RecordedY", "var:Near", None, x=220, y=100)
        before = parse_document(raw)
        projection = project_timeline(before, identity, lanes=("camera",))
        result = next(c for c in projection.cues if c.title == "Abstand: (RecordedX, RecordedY) zu (220, 100) → Near")
        self.assertEqual((result.lane, result.step_type), ("result", "MeasureGameValueGapStep"))
        saved_pan = next(c for c in projection.cues if c.title == "Kamera zu gemerktem X schwenken: Lead")
        self.assertEqual(saved_pan.source_index + 1, result.source_index)
        index = resolve_timeline_cue(before, identity, saved_pan.token)
        edited = replace_sequence_step(raw, identity, index, CAMERA_SAVED_PAN_KIND, None, None, "var:Exit", None)
        after = parse_document(edited)
        old_seq = next(s for s in before.interaction_sequences if _identity(s) == identity)
        new_seq = next(s for s in after.interaction_sequences if _identity(s) == identity)
        self.assertEqual(old_seq.steps[:index] + old_seq.steps[index + 1:],
                         new_seq.steps[:index] + new_seq.steps[index + 1:])
        fresh = next(c for c in project_timeline(after, identity, lanes=("camera",)).cues
                     if c.source_index == result.source_index)
        self.assertNotEqual(fresh.token, result.token)
        self.assertEqual(sequence_step_fields(edited, identity, resolve_timeline_cue(after, identity, fresh.token))[:7],
                         (ROOM_POINT_DISTANCE_KIND, "var:RecordedX", "var:RecordedY", "var:Near", None, 220, 100))

    def test_selected_music_card_changes_only_its_named_layer(self):
        from adventure_studio.scumm_project import MUSIC_LEVEL_KIND, MusicAsset, canonical_json
        from adventure_studio.studio_sequences import (_identity, append_selected_sequence_step,
                                                       replace_sequence_step, sequence_step_fields)

        original = next(a for a in self.document.music_assets if a.id == "EvacuationTheme")
        layers = tuple(MusicAsset(name, original.midi) for name in ("LeadLayer", "AlternateLayer"))
        raw = canonical_json(replace(self.document, music_assets=(*self.document.music_assets, *layers)))
        for kind, percent, seconds in (("Musik starten", None, None), (MUSIC_LEVEL_KIND, 35, .25),
                                       ("Musik stoppen", None, None)):
            raw = append_selected_sequence_step(raw, IDENTITY, kind, None, None, "LeadLayer", percent, x=seconds)
        before = parse_document(raw)
        audio = project_timeline(before, IDENTITY, lanes=("audio",))
        card = next(c for c in audio.cues if c.title == "Musiklautstärke auf 35 % (0.25 s): LeadLayer")
        self.assertEqual(card.lane, "audio")
        i = resolve_timeline_cue(before, IDENTITY, card.token)
        self.assertEqual(sequence_step_fields(raw, IDENTITY, i)[:6],
                         (MUSIC_LEVEL_KIND, None, None, "LeadLayer", 35, .25))
        updated = replace_sequence_step(raw, IDENTITY, i, MUSIC_LEVEL_KIND, None, None, "AlternateLayer", 48, x=0)
        after = parse_document(updated)
        old_seq = next(s for s in before.interaction_sequences if _identity(s) == IDENTITY)
        new_seq = next(s for s in after.interaction_sequences if _identity(s) == IDENTITY)
        self.assertEqual(old_seq.steps[:i] + old_seq.steps[i+1:], new_seq.steps[:i] + new_seq.steps[i+1:])
        self.assertEqual(before.rooms, after.rooms)
        self.assertEqual(new_seq.steps[i-1].music_id, "LeadLayer")
        self.assertEqual(new_seq.steps[i+1].music_id, "LeadLayer")
        self.assertEqual(sequence_step_fields(updated, IDENTITY, i)[:6],
                         (MUSIC_LEVEL_KIND, None, None, "AlternateLayer", 48, 0))
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(after, IDENTITY, card.token)

    def test_selected_score_wait_is_a_pinned_sync_card_and_keeps_adjacent_scene_actions(self):
        from adventure_studio.scumm_music_loop import MUSIC_RESUME_KIND, MUSIC_WAIT_KIND
        from adventure_studio.scumm_project import MusicAsset, canonical_json
        from adventure_studio.studio_sequences import (_identity, append_selected_sequence_step,
                                                       replace_sequence_step, sequence_step_fields)

        original = next(a for a in self.document.music_assets if a.id == "EvacuationTheme")
        layers = tuple(MusicAsset(name, original.midi) for name in ("LeadLayer", "AlternateLayer"))
        raw = canonical_json(replace(self.document, music_assets=(*self.document.music_assets, *layers)))
        raw = append_selected_sequence_step(raw, IDENTITY, MUSIC_WAIT_KIND, None, None, "LeadLayer", 7)
        raw = append_selected_sequence_step(raw, IDENTITY, MUSIC_RESUME_KIND, None, None, "LeadLayer", 4)
        before = parse_document(raw)
        camera = project_timeline(before, IDENTITY, lanes=("camera",))
        wait = next(c for c in camera.cues if c.title == "Auf Musikschlag warten 7: LeadLayer")
        self.assertEqual(wait.lane, "sync")
        self.assertNotIn("Musik bei Schlag fortsetzen 4: LeadLayer", [c.title for c in camera.cues])
        i = resolve_timeline_cue(before, IDENTITY, wait.token)
        self.assertEqual(sequence_step_fields(raw, IDENTITY, i)[:5],
                         (MUSIC_WAIT_KIND, None, None, "LeadLayer", 7))
        changed = replace_sequence_step(raw, IDENTITY, i, MUSIC_WAIT_KIND, None, None, "AlternateLayer", 5)
        after = parse_document(changed)
        prior = next(s for s in before.interaction_sequences if _identity(s) == IDENTITY)
        updated = next(s for s in after.interaction_sequences if _identity(s) == IDENTITY)
        self.assertEqual(prior.steps[:i] + prior.steps[i+1:], updated.steps[:i] + updated.steps[i+1:])
        self.assertEqual(updated.steps[i+1].music_id, "LeadLayer")
        self.assertEqual(sequence_step_fields(changed, IDENTITY, i)[:5],
                         (MUSIC_WAIT_KIND, None, None, "AlternateLayer", 5))
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(after, IDENTITY, wait.token)

    def test_queued_music_is_not_a_wait_and_can_be_edited_without_touching_camera_or_status(self):
        from adventure_studio.scumm_music_queue import QUEUE_MUSIC_KIND
        from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, MusicAsset, canonical_json
        from adventure_studio.studio_sequences import (_identity, append_selected_sequence_step,
                                                       replace_sequence_step, sequence_step_fields)

        midi = next(a.midi for a in self.document.music_assets if a.id == "EvacuationTheme")
        assets = tuple(MusicAsset(name, midi) for name in ("LeadLayer", "AlternateLayer"))
        raw = canonical_json(replace(self.document, music_assets=(*self.document.music_assets, *assets)))
        raw = append_selected_sequence_step(raw, IDENTITY, QUEUE_MUSIC_KIND,
                                            "EvacuationTheme", None, "LeadLayer", 7)
        raw = append_selected_sequence_step(raw, IDENTITY, MUSIC_STATUS_VALUE_KIND,
                                            "LeadLayer", None, "var:PendingCue", None)
        before = parse_document(raw)
        audio = project_timeline(before, IDENTITY, lanes=("audio",))
        task = next(c for c in audio.cues if c.step_type == "QueueMusicStartStep")
        self.assertEqual(task.lane, "audio")
        self.assertIsNone(task.explicit_seconds)
        self.assertIn("EvacuationTheme, Schlag 7 → LeadLayer", task.title)
        self.assertNotIn(task, project_timeline(before, IDENTITY, lanes=("camera",)).cues)
        i = resolve_timeline_cue(before, IDENTITY, task.token)
        edited = replace_sequence_step(raw, IDENTITY, i, QUEUE_MUSIC_KIND,
                                       "EvacuationTheme", None, "AlternateLayer", 8)
        after = parse_document(edited)
        old_seq = next(s for s in before.interaction_sequences if _identity(s) == IDENTITY)
        new_seq = next(s for s in after.interaction_sequences if _identity(s) == IDENTITY)
        self.assertEqual(old_seq.steps[:i] + old_seq.steps[i+1:], new_seq.steps[:i] + new_seq.steps[i+1:])
        self.assertEqual(sequence_step_fields(edited, IDENTITY, i)[:5],
                         (QUEUE_MUSIC_KIND, "EvacuationTheme", None, "AlternateLayer", 8))
        self.assertEqual(sequence_step_fields(edited, IDENTITY, i+1)[:4],
                         (MUSIC_STATUS_VALUE_KIND, "LeadLayer", None, "var:PendingCue"))
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(after, IDENTITY, task.token)

    def test_music_cancellation_moves_in_sound_lane_without_editing_camera_or_status(self):
        from adventure_studio.scumm_music_queue import CLEAR_MUSIC_QUEUE_KIND, QUEUE_MUSIC_KIND
        from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, MusicAsset, canonical_json
        from adventure_studio.studio_sequences import (_identity, append_selected_sequence_step,
                                                       modify_sequence_step, sequence_step_fields)

        original = next(a for a in self.document.music_assets if a.id == "EvacuationTheme")
        raw = canonical_json(replace(self.document,
                                    music_assets=(*self.document.music_assets, MusicAsset("AlarmLayer", original.midi))))
        raw = append_selected_sequence_step(raw, IDENTITY, QUEUE_MUSIC_KIND,
                                            "EvacuationTheme", None, "AlarmLayer", 7)
        raw = append_selected_sequence_step(raw, IDENTITY, CLEAR_MUSIC_QUEUE_KIND, None, None, None, None)
        raw = append_selected_sequence_step(raw, IDENTITY, MUSIC_STATUS_VALUE_KIND,
                                            "AlarmLayer", None, "var:PendingCue", None)
        before = parse_document(raw)
        audio = project_timeline(before, IDENTITY, lanes=("audio",))
        cancel = next(c for c in audio.cues if c.title == CLEAR_MUSIC_QUEUE_KIND)
        self.assertEqual(cancel.lane, "audio")
        self.assertNotIn(cancel, project_timeline(before, IDENTITY, lanes=("camera",)).cues)
        i = resolve_timeline_cue(before, IDENTITY, cancel.token)
        edited = modify_sequence_step(raw, IDENTITY, i, "Nach oben")
        after = parse_document(edited)
        old_seq = next(s for s in before.interaction_sequences if _identity(s) == IDENTITY)
        new_seq = next(s for s in after.interaction_sequences if _identity(s) == IDENTITY)
        self.assertEqual(new_seq.steps, old_seq.steps[:i-1] + (old_seq.steps[i], old_seq.steps[i-1])
                         + old_seq.steps[i+1:])
        self.assertEqual(sequence_step_fields(edited, IDENTITY, i-1)[:4],
                         (CLEAR_MUSIC_QUEUE_KIND, None, None, None))
        self.assertEqual(sequence_step_fields(edited, IDENTITY, i+1)[:4],
                         (MUSIC_STATUS_VALUE_KIND, "AlarmLayer", None, "var:PendingCue"))
        with self.assertRaisesRegex(ValueError, "nicht mehr aktuell"):
            resolve_timeline_cue(after, IDENTITY, cancel.token)
