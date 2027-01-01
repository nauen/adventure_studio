"""One basic ordinary room sound workflow reuses the already imported VOC."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import import_room_sound
from adventure_studio.studio_room_ambience import prepare_room_ambience, adopt_room_ambience
from adventure_studio.scumm_project import parse_document

class RoomAmbienceReuseTest(unittest.TestCase):
    def test_imported_original_can_become_a_persistent_room_track_without_duplicate(self):
        with TemporaryDirectory() as work:
            _, raw=parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        file=Path(__file__).resolve().parents[1]/"examples/professor_chapter/audio/Office-Originalmusik.voc"
        raw=import_room_sound(raw,"Office","OfficeOriginalmusik",str(file))
        before=parse_document(raw)
        review=prepare_room_ambience(raw,"Office|OfficeOriginalmusik",["Office"],"Originalmusik","Originalmusik",False)
        result=parse_document(adopt_room_ambience(raw,"Office|OfficeOriginalmusik",["Office"],"Originalmusik",
                                                 "Originalmusik",False,review.ticket))
        self.assertEqual(result.sound_assets,before.sound_assets)
        self.assertEqual(result.rooms,before.rooms)
        self.assertEqual(result.room_cues[:-2],before.room_cues)
        entry,exit_=result.room_cues[-2:]
        self.assertTrue(entry.start_on_entry and entry.repeat_until_stopped)
        self.assertTrue(exit_.start_on_exit)
        self.assertEqual(exit_.steps[0].sound_id,"OfficeOriginalmusik")
