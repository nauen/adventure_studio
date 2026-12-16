"""Station 7 RED contract for a named background cue started on room entry."""
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project


class NativeRoomEntryCueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.original = json.loads(raw)

    def test_arrival_starts_only_the_selected_room_cue_and_keeps_native_exit(self):
        cue = {
            "room": "Service", "id": "Arrival", "label": "Begrüßung",
            "steps": [
                {"type": "sound_effect", "operation": "start", "sound_id": "StationSiren"},
                {"type": "delay_seconds", "seconds": 2},
                {"type": "sound_effect", "operation": "stop", "sound_id": "StationSiren"},
            ],
            "on_cancel": [{"type": "sound_effect", "operation": "stop", "sound_id": "StationSiren"}],
        }

        def compile_project(enabled):
            draft = dict(self.original, room_cues=[dict(cue, start_on_entry=True) if enabled else cue])
            _, reopened = parse_studio_project(canonical_studio_project(self.story, json.dumps(draft)))
            saved = json.loads(reopened)
            self.assertEqual(saved["room_cues"], draft["room_cues"])
            self.assertEqual(saved["interaction_sequences"], self.original["interaction_sequences"])
            doc = parse_document(reopened)
            sources = {}
            for room in doc.rooms:
                sources[room.name] = inject_interaction_sequences(
                    scummc_room_source(room), room.name, doc.interaction_sequences,
                    doc.actors, doc.costumes, room, doc.sound_assets, inventory_rooms=doc.rooms,
                    music_assets=doc.music_assets, room_cues=doc.room_cues)
            return sources

        old = compile_project(False)
        new = compile_project(True)
        self.assertEqual({name: src for name, src in new.items() if name != "Service"},
                         {name: src for name, src in old.items() if name != "Service"})
        service = new["Service"]
        symbol = re.search(r"local script (ASRoomCue\w*)\(\)", service)[1]
        entry = service.split("local script entry()", 1)[1].split("\n    }", 1)[0]
        self.assertEqual(entry.count(f"{symbol}();"), 1)
        self.assertLess(entry.index("ResRoom::showCursor();"), entry.index(f"{symbol}();"))
        self.assertNotIn("delaySeconds(2);", entry)
        self.assertEqual(service.replace(f"        if (!isScriptRunning({symbol})) {symbol}();\n", "", 1),
                         old["Service"])
        room_exit = service.split("local script exit()", 1)[1].split("\n    }", 1)[0]
        self.assertIn(f"stopScript({symbol});", room_exit)
        self.assertIn("stopSound(StationSiren);", room_exit)

    def test_existing_cue_keeps_trigger_on_rename_and_can_switch_back(self):
        from adventure_studio.studio_sequences import save_room_cue

        raw, cue_id = save_room_cue(json.dumps(self.original), "Service", None, "Ankunft", start_on_entry=True)
        renamed, same = save_room_cue(raw, "Service", cue_id, "Hinweis")
        self.assertEqual(same, cue_id)
        self.assertTrue(parse_document(renamed).room_cues[0].start_on_entry)
        manual, _ = save_room_cue(renamed, "Service", cue_id, "Hinweis", start_on_entry=False)
        self.assertNotIn("start_on_entry", json.loads(manual)["room_cues"][0])
        with self.assertRaisesRegex(ValueError, "Startauslösung"):
            save_room_cue(raw, "Service", cue_id, "Hinweis", start_on_entry="entry")
