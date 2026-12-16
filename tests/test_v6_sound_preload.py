"""A preload is a resource operation, not a playback or Escape end state."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, import_room_sound, set_sequence_skippable


SOUND = "PreparedAlarmTest"
KIND = "Sound vorladen"


class SoundPreloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            root = Path(work)
            cls.story, native = parse_studio_project(author_project(EXAMPLE.read_text(), root))
            voc = root / "preload-test.voc"
            voc.write_bytes(original_voc_effect(frequency=1250, duration_ms=1500))
            cls.native = import_room_sound(native, "Service", SOUND, str(voc))

    def append(self, native, kind, *, hotspot="AlarmPanel", verb="Pull"):
        return append_sequence_step(native, "Service", hotspot, verb, kind, None, None, SOUND, None)

    def source(self, native):
        _, restored = parse_studio_project(canonical_studio_project(self.story, native))
        doc = parse_document(restored)
        room = next(item for item in doc.rooms if item.name == "Service")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes,
                                            room, (*doc.sound_assets, *doc.device_sound_assets))

    def test_preload_and_play_are_separate_native_operations(self):
        only_prepared = self.source(self.append(self.native, KIND))
        self.assertIn(f"loadSound({SOUND});", only_prepared)
        self.assertNotIn(f"startSound({SOUND});", only_prepared)
        armed = self.append(self.append(self.native, KIND), "Sound starten", hotspot="StatusPanel")
        source = self.source(armed)
        self.assertEqual(source.count(f"loadSound({SOUND});"), 1)
        self.assertEqual(source.count(f"startSound({SOUND});"), 1)

    def test_preload_does_not_replace_the_existing_skip_playback_commit(self):
        playing = self.append(self.native, "Sound starten")
        prepared = self.append(playing, KIND)
        native = set_sequence_skippable(prepared, "Service|AlarmPanel|Pull", True)
        source = self.source(native)
        self.assertEqual(source.count(f"loadSound({SOUND});"), 1)
        self.assertEqual(source.count(f"startSound({SOUND});"), 2)

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_chooses_only_room_sounds_for_preload(self):
        from adventure_studio.studio_gradio import make_app

        ui = make_app()
        components = {item["props"].get("elem_id"): item for item in ui.config["components"]}
        self.assertIn((KIND, KIND), map(tuple, components["native-action-kind"]["props"]["choices"]))
        labels, = [f for f in ui.fns.values() if getattr(f.fn, "__name__", "") == "native_action_labels"]
        target = next(i for i, control in enumerate(labels.outputs) if control.elem_id == "native-action-target")

        def choices(raw, room, kind, value):
            return labels.fn(kind, raw, room, target=value)[target]

        service = choices(self.native, "Service", KIND, "StatusPanel")
        self.assertEqual(service["value"], None)
        self.assertIn((f"Sound: {SOUND}", SOUND), service["choices"])
        self.assertNotIn((f"Sound: {SOUND}", SOUND), choices(self.native, "Control", KIND, SOUND)["choices"])
        self.assertTrue(all(label.startswith("Sound: ") for label, _ in service["choices"]))
