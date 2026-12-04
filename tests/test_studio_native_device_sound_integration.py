"""Contract for connecting validated SOUN assets to the existing Studio.

This contract is staged ahead of the actual shared-model wiring.
"""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_device_sound_probe import make_device_sound_probe_variants
from adventure_studio.scumm_project import (
    InteractionSequence, SoundAsset, SoundEffectStep, VoiceLineStep, canonical_json,
    export_document, parse_document,
)
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_native_device_sound import create_device_sound
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, assign_room_device_sound, compose_story_project, room_action_sound_ids, room_sound_ids,
)


class DeviceSoundIntegrationContract(unittest.TestCase):
    def setUp(self):
        story = Path(__file__).resolve().parents[1] / "examples" / "station_story.json"
        self.story = story.read_text(encoding="utf-8")
        base = parse_document(compose_story_project(self.story))
        self.ordinary_voice = SoundAsset("OriginalCaptionVoice", "Control", original_voc_effect())
        self.before = replace(base, sound_assets=(self.ordinary_voice,))
        self.selected = create_device_sound("Control", "ConsoleSignal", make_device_sound_probe_variants())

    def test_device_sound_roundtrips_as_one_action_resource_and_real_native_bytes(self):
        raw = assign_room_device_sound(canonical_json(self.before), self.selected)
        self.assertEqual(room_sound_ids(raw, "Control"), ("OriginalCaptionVoice",))
        self.assertEqual(set(room_action_sound_ids(raw, "Control")), {"OriginalCaptionVoice", "ConsoleSignal"})
        self.assertEqual(room_action_sound_ids(raw, "Service"), ())
        raw = append_sequence_step(raw, "Control", "Door", "Push", "Sound starten",
                                   None, None, "ConsoleSignal", None)
        stored = canonical_studio_project(self.story, raw)
        story, native = parse_studio_project(stored)
        self.assertEqual(canonical_studio_project(story, native), stored)
        authored = parse_document(native)
        self.assertEqual(authored.sound_assets, self.before.sound_assets)
        self.assertEqual(authored.device_sound_assets, (self.selected,))
        cue, = [s for s in authored.interaction_sequences if
                (s.room, s.hotspot_id, s.verb) == ("Control", "Door", "Push")]
        self.assertEqual(cue.steps, (SoundEffectStep("ConsoleSignal", "start"),))
        self.assertEqual(authored.rooms, self.before.rooms)
        room, = [r for r in authored.rooms if r.name == "Control"]
        rendered = inject_interaction_sequences(
            scummc_room_source(room), room.name, authored.interaction_sequences,
            authored.actors, authored.costumes, room, (*authored.sound_assets, *authored.device_sound_assets),
        )
        self.assertIn('sound ConsoleSignal = "ConsoleSignal.soun";', rendered)
        self.assertIn("startSound(ConsoleSignal);", rendered)
        with TemporaryDirectory() as work:
            output = Path(work)
            export_document(authored, output)
            self.assertEqual((output / "ConsoleSignal.soun").read_bytes(), self.selected.soun)
            self.assertEqual((output / "OriginalCaptionVoice.voc").read_bytes(), self.ordinary_voice.voc)
            self.assertFalse((output / "ConsoleSignal.voc").exists())

    def test_voice_dialogue_may_only_reference_a_dedicated_voc(self):
        raw = assign_room_device_sound(canonical_json(self.before), self.selected)
        doc = parse_document(raw)
        line = InteractionSequence("Control", "Door", "Open", (VoiceLineStep("ConsoleSignal", "Check"),))
        with self.assertRaisesRegex(ValueError, "room VOC"):
            canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, line)))

    def test_no_device_asset_means_no_new_saved_field(self):
        self.assertNotIn("device_sound_assets", canonical_studio_project(self.story, canonical_json(self.before)))
