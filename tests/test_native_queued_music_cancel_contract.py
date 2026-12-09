"""Cancel a pending music request without stopping the current themes."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
import test_native_queued_music as fixture

KEY, TARGET = fixture.KEY, fixture.TARGET

CLEAR_MUSIC_QUEUE = "Vorgemerkte Musikbefehle verwerfen"


class CancelPendingMusicContract(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NativeQueuedMusicContract.setUpClass()
        cls.raw = fixture.NativeQueuedMusicContract.raw

    def add(self, raw, kind, source=None, target=None, beat=None):
        return append_sequence_step(raw, *KEY, kind, source, None, target, beat)

    def test_clear_precedes_the_authored_status_sample_even_on_escape(self):
        raw = self.add(self.raw, CLEAR_MUSIC_QUEUE)
        raw = self.add(raw, MUSIC_STATUS_VALUE_KIND, TARGET, "var:Playback")
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(sequence_step_fields(raw, "|".join(KEY), 0)[:5],
                         (CLEAR_MUSIC_QUEUE, None, None, None, None))
        room = next(x for x in doc.rooms if x.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            self.assertLess(text.index("imClearQueue();"), text.index("imGetSoundStatus("))
            self.assertEqual(text.count("imClearQueue();"), 1)
            self.assertNotIn("imStopSound(", text)
            self.assertNotIn("stopMusic(", text)
