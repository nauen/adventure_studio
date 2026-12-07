from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from replay_station_player_files import stage_player_files


class StationPlayerFileTest(unittest.TestCase):
    def test_native_folder_never_includes_editable_story_but_keeps_optional_voice(self):
        for voiced in (False, True):
            with self.subTest(voiced=voiced), TemporaryDirectory() as work:
                root = Path(work)
                archive = root / "studio.zip"
                resources = {"tentacle.000": b"Index", "tentacle.001": b"Rooms"}
                if voiced:
                    resources["tentacle.sou"] = b"Recorded voices"
                metadata = {"project.json": b"Native plan", "game-goal.json": b"Expected ending",
                            "story.json": b"Author notes"}
                with ZipFile(archive, "w") as zip_file:
                    for name, payload in (resources | metadata).items():
                        zip_file.writestr(name, payload)
                digest = sha256(archive.read_bytes()).hexdigest()
                with self.assertRaisesRegex(ValueError, "does not match"):
                    stage_player_files(archive, "0" * 64, root / "wrong")
                player, evidence, hits = stage_player_files(archive, digest, root / "good")
                self.assertEqual(hits, {name: sha256(payload).hexdigest() for name, payload in resources.items()})
                self.assertEqual({p.name: p.read_bytes() for p in player.iterdir()}, resources)
                self.assertEqual({p.name for p in evidence.iterdir()}, {"project.json", "game-goal.json"})
                self.assertEqual(sha256(archive.read_bytes()).hexdigest(), digest)
