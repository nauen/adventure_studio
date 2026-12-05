"""RED contract: a named room cue is data in the ordinary Studio project."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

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

    def test_warning_steps_and_both_references_survive_a_normal_studio_save(self):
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
