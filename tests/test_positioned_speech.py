"""Line placement keeps speaker, recorded voice and the rest of the scene."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_classic_voice_link import project_classic_voice_plan
from adventure_studio.scumm_project import VoiceLineStep, canonical_json, parse_document
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_sequences import replace_sequence_step, sequence_step_fields
import test_studio_native_voice_marked_project as voice_fixture


class PositionedSpeechTest(unittest.TestCase):
    def setUp(self):
        fixture = voice_fixture.MarkedVoiceProjectTest()
        fixture.setUp()
        self.room, self.key, self.baseline = fixture.room, fixture.key, fixture.baseline

    def authored(self, doc):
        return parse_document(replace_sequence_step(
            canonical_json(doc), self.key, 0, "Gesprochene Zeile", None, None,
            "Greeting", None, 81, 140, "center", "The room is ready."
        ))

    def test_existing_form_preserves_marks_and_translated_line(self):
        seq, = self.baseline.interaction_sequences
        marked = replace(seq.steps[0], native_mouth_ticks=(42, 94))
        doc = self.authored(replace(self.baseline, interaction_sequences=(replace(seq, steps=(marked,)),)))
        updated = doc.interaction_sequences[0].steps[0]
        self.assertEqual(updated.native_mouth_ticks, (42, 94))
        self.assertEqual(updated.variants, marked.variants)
        self.assertEqual(sequence_step_fields(canonical_json(doc), self.key, 0)[5:8], (81, 140, "center"))

    def test_regular_export_places_the_real_ego_line_and_leaves_next_line_normal(self):
        doc = self.authored(self.baseline)
        seq, = doc.interaction_sequences
        thought = VoiceLineStep(None, "Maybe later.", thought=True)
        room = next(r for r in doc.rooms if r.name == self.room)
        src = inject_interaction_sequences(scummc_room_source(room), self.room,
            (replace(seq, steps=(*seq.steps, thought)),), doc.actors, doc.costumes, room, doc.sound_assets)
        self.assertEqual(src.count("actorPrintAt(81,140);"), 2)
        self.assertEqual(src.count("actorPrintCenter();"), 2)
        self.assertIn('actorPrint("The room is ready.");', src)
        self.assertIn('actorPrint("Maybe later.");', src)
        self.assertIn("actorPrintOverhead();", src)

    def test_position_requires_complete_integer_coordinates(self):
        with self.assertRaisesRegex(ValueError, "Koordinaten"):
            replace_sequence_step(canonical_json(self.baseline), self.key, 0,
                                  "Gesprochene Zeile", None, None, "Greeting", None,
                                  81, None, "left", "The room is ready.")

    def test_native_voice_tag_and_escape_keep_their_existing_effects(self):
        seq, = self.baseline.interaction_sequences
        marked = replace(seq.steps[0], native_mouth_ticks=(42, 94))
        doc = self.authored(replace(self.baseline, interaction_sequences=(replace(seq, steps=(marked,)),)))
        room = next(r for r in doc.rooms if r.name == self.room)
        plan = project_classic_voice_plan(doc)
        src = inject_interaction_sequences(scummc_room_source(room), self.room, doc.interaction_sequences,
                    doc.actors, doc.costumes, room, doc.sound_assets, classic_voices=plan)
        tag = plan[0].resource.tag()
        self.assertIn(f'actorPrint("{tag}" "The room is ready.");', src)
        self.assertRegex(src, r"stopTalking[(][)];\n +egoPrintBegin[(][)];")

    def test_old_speech_is_unchanged_when_project_has_no_position(self):
        raw = canonical_json(self.baseline)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertNotIn('"placement":', raw)
        self.assertEqual(SpeechPlacement.from_form(320, 100, "default"), None)
