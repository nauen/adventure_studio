"""RED contract: a named room cue is data in the ordinary Studio project."""
import copy
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from examples.build_station import EXAMPLE, author_project


class NativeRoomCuePersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.original = json.loads(native)

    def test_existing_station_reopens_without_a_new_field_or_changed_interaction(self):
        saved = canonical_studio_project(self.story, json.dumps(self.original))
        story, native = parse_studio_project(saved)
        self.assertEqual(story, self.story)
        self.assertEqual(json.loads(native), self.original)

    def warning_project(self):
        edited = copy.deepcopy(self.original)
        light = {"type": "set_object_state", "hotspot_id": "AlarmPanel", "state": 1}
        stop_audio = {"type": "sound_effect", "sound_id": "StationSiren", "operation": "stop"}
        cue = {
            "room": "Service", "id": "Warning", "label": "Warnsignal",
            "steps": [
                {"type": "sound_effect", "sound_id": "StationSiren", "operation": "start"},
                {"type": "delay_seconds", "seconds": 3},
                stop_audio, light,
            ],
            "on_cancel": [stop_audio, light],
        }
        edited["room_cues"] = [cue]
        for interaction in edited["interaction_sequences"]:
            if (interaction["room"], interaction["verb"]) != ("Service", "Push"):
                continue
            if interaction["hotspot_id"] == "AlarmPanel":
                start_audio = {"type": "sound_effect", "sound_id": "StationSiren", "operation": "start"}
                index = interaction["steps"].index(start_audio)
                interaction["steps"][index] = {"type": "room_cue", "operation": "start", "cue_id": "Warning"}
            elif interaction["hotspot_id"] == "StatusPanel":
                interaction["steps"].append({"type": "room_cue", "operation": "stop", "cue_id": "Warning"})

        return edited

    def test_warning_steps_and_both_references_survive_a_normal_studio_save(self):
        edited = self.warning_project()
        # This fixture describes the persisted editor output; it is not an
        # alternative authoring path and does not stand in for the browser test.
        saved = canonical_studio_project(self.story, json.dumps(edited))
        story, native = parse_studio_project(saved)
        self.assertEqual(story, self.story)
        restored = json.loads(native)
        self.assertEqual(restored["room_cues"], edited["room_cues"])
        self.assertEqual(restored["interaction_sequences"], edited["interaction_sequences"])

        # Labels are user-facing, but references must use an invariant ID.
        restored["room_cues"][0]["label"] = "Alarmablauf"
        renamed = canonical_studio_project(story, json.dumps(restored))
        _, native = parse_studio_project(renamed)
        self.assertEqual(json.loads(native)["interaction_sequences"], edited["interaction_sequences"])


    def test_regular_room_export_runs_the_same_native_cancel_for_status_and_exit(self):
        doc = parse_document(json.dumps(self.warning_project()))
        service = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(
            scummc_room_source(service), service.name, doc.interaction_sequences,
            doc.actors, doc.costumes, service, doc.sound_assets,
            inventory_rooms=doc.rooms, music_assets=doc.music_assets, room_cues=doc.room_cues,
        )
        routine = re.search(r"local script (ASRoomCue\w*)\(\)", source)
        self.assertIsNotNone(routine)
        symbol = routine[1]
        self.assertLess(source.index("sound StationSiren"), routine.start())
        self.assertLess(source.index("object AlarmPanel;"), routine.start())
        body = source[routine.end():].split("    }", 1)[0]
        self.assertRegex(body, r"startSound\(StationSiren\);\s+delaySeconds\(3\);\s+stopSound\(StationSiren\);")
        start = source.split("object AlarmPanel {", 1)[1].split("    object ", 1)[0]
        self.assertIn(f"if (!isScriptRunning({symbol})) {symbol}();", start)
        status = source.split("object StatusPanel {", 1)[1].split("    object ", 1)[0]
        room_exit = source.split("local script exit()", 1)[1].split("    local script ", 1)[0]
        for branch in (status, room_exit):
            self.assertRegex(branch, rf"if \(isScriptRunning\({symbol}\)\) \{{\s+stopScript\({symbol}\);"
                                     r"\s+stopSound\(StationSiren\);\s+setObjectState\(AlarmPanel,1\);")

    def test_dangling_cue_reference_and_wait_during_cleanup_are_not_silently_kept(self):
        edited = self.warning_project()
        edited["room_cues"][0]["id"] = "Other"
        with self.assertRaisesRegex(ValueError, "vorhandenen Hintergrundablauf"):
            parse_document(json.dumps(edited))
        edited = self.warning_project()
        edited["room_cues"][0]["on_cancel"].append({"type": "delay_seconds", "seconds": 1})
        with self.assertRaisesRegex(ValueError, "nicht verfügbar"):
            parse_document(json.dumps(edited))
