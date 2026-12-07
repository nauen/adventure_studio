"""Check the real Station source and the deterministic audio upload."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_room_entry_fixture import prepare_sound, verify_service_fixture


class StationRoomEntryFixtureTest(unittest.TestCase):
    def test_asset_is_uploadable_and_independent_of_existing_alarm(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
            document = parse_document(raw)
            verify_service_fixture(document)
            actual = prepare_sound(work)
            first = actual.read_bytes()
            self.assertEqual(first, prepare_sound(work).read_bytes())
            self.assertTrue(first.startswith(b"Creative Voice File\x1a"))
            self.assertNotEqual(first, next(asset.voc for asset in document.sound_assets
                                           if asset.id == "StationSiren"))
