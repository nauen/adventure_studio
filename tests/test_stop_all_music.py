from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_music_stop_all import STOP_ALL_MUSIC_KIND, StopAllMusicStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_music_bus_stop_scenario import PANEL, ROOM, seed


class StopAllMusicContractTest(TestCase):
    def test_scoped_stop_roundtrips_without_reinterpreting_legacy_full_stop(self):
        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", STOP_ALL_MUSIC_KIND, None, None, None, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        [selected] = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close")]
        self.assertEqual(selected.steps, (StopAllMusicStep(),))
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Close", 0)[0], STOP_ALL_MUSIC_KIND)
        room = next(r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, doc.sound_assets,
                                               inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        self.assertEqual(emitted.count("imStopAllSounds(); soundKludge([-1]);"), 1)
        self.assertEqual(emitted.count("stopMusic();"), 1)
