"""Prepare the two real stock-resource pressure waves without editing the model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, import_room_sound, save_room_cue,
    set_sequence_skippable,
)


ROOM = "Service"
TARGET = "RetentionSignal"
PRESSURE = ("RetentionFirstWave", "RetentionSecondWave")
SAMPLES = 600_000


def retention_fixture(work):
    story, native = parse_studio_project(author_project(EXAMPLE.read_text(), work))
    sounds = {TARGET: original_voc_effect(frequency=1250)}
    for index, name in enumerate(PRESSURE):
        sounds[name] = encode_raw_pcm(bytes([128 + index]) * SAMPLES).data
    for name, voc in sounds.items():
        path = work / f"{name}.voc"
        path.write_bytes(voc)
        native = import_room_sound(native, ROOM, name, str(path))
    return canonical_studio_project(story, native), sounds


class V6SoundRetentionFixtureTest(unittest.TestCase):
    def test_two_independent_voc_sources_are_roundtrip_ready_and_not_played(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            saved, expected = retention_fixture(folder)
            _, native = parse_studio_project(saved)
            doc = parse_document(native)
            sounds = {item.id: item.voc for item in doc.sound_assets if item.room == ROOM and item.id in expected}
            self.assertEqual(sounds, expected)
            self.assertNotEqual(sounds[PRESSURE[0]], sounds[PRESSURE[1]])
            for name in PRESSURE:
                # The VOC sample block's 24-bit length includes rate and codec.
                self.assertEqual(int.from_bytes(sounds[name][27:30], "little") - 2, SAMPLES)
                self.assertGreater(SAMPLES, 550_000)
            self.assertTrue(all(getattr(step, "sound_id", None) not in expected
                                for sequence in doc.interaction_sequences for step in sequence.steps))
            resources = folder / "export"
            export_document(doc, resources)
            for name, voc in expected.items():
                self.assertEqual((resources / f"{name}.voc").read_bytes(), voc)

    def test_retention_commands_are_not_playback(self):
        with TemporaryDirectory() as work:
            saved, _ = retention_fixture(Path(work))
        story, native = parse_studio_project(saved)
        # Existing sound playing and a later cache action remain distinct.
        for caption in ("Sound starten", "Sound im Speicher halten",
                        "Sound für Speicherfreigabe vormerken", "Sound-Speicherschutz aufheben"):
            native = append_sequence_step(native, ROOM, "AlarmPanel", "Pull", caption, None, None, TARGET, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, native))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets)
        self.assertEqual(source.count(f"startSound({TARGET});"), 1)
        for name in ("lockSound", "nukeSound", "unlockSound"):
            self.assertEqual([line.strip() for line in source.splitlines()].count(f"{name}({TARGET});"), 1)
        self.assertNotIn(f"stopSound({TARGET});", source)

    def test_skip_resolves_final_lock_without_repeating_preload_or_eviction_hint(self):
        with TemporaryDirectory() as work:
            saved, _ = retention_fixture(Path(work))
        _, native = parse_studio_project(saved)
        for caption in ("Sound vorladen", "Sound starten", "Sound im Speicher halten",
                        "Sound für Speicherfreigabe vormerken", "Sound-Speicherschutz aufheben"):
            native = append_sequence_step(native, ROOM, "AlarmPanel", "Pull", caption, None, None, TARGET, None)
        doc = parse_document(set_sequence_skippable(native, "Service|AlarmPanel|Pull", True))
        room = next(item for item in doc.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets)
        self.assertEqual(source.count(f"loadSound({TARGET});"), 1)
        self.assertEqual(source.count(f"nukeSound({TARGET});"), 1)
        self.assertEqual([line.strip() for line in source.splitlines()].count(f"lockSound({TARGET});"), 1)
        self.assertEqual(source.count(f"unlockSound({TARGET});"), 2)
        self.assertEqual(source.count(f"startSound({TARGET});"), 2)

    def test_cancelling_a_background_cue_can_release_its_tones(self):
        with TemporaryDirectory() as work:
            saved, _ = retention_fixture(Path(work))
        _, native = parse_studio_project(saved)
        native, cue_id = save_room_cue(native, ROOM, None, "Alarmton schützen")
        native = edit_room_cue_action(native, ROOM, cue_id, "steps", "append",
                                      kind="Sound im Speicher halten", target_id=TARGET)
        native = edit_room_cue_action(native, ROOM, cue_id, "on_cancel", "append",
                                      kind="Sound-Speicherschutz aufheben", target_id=TARGET)
        native = edit_room_cue_action(native, ROOM, cue_id, "on_cancel", "append",
                                      kind="Sound für Speicherfreigabe vormerken", target_id=TARGET)
        cue = next(cue for cue in parse_document(native).room_cues if cue.id == cue_id)
        self.assertEqual([step.operation for step in cue.steps], ["lock"])
        self.assertEqual([step.operation for step in cue.on_cancel], ["unlock", "nuke"])
