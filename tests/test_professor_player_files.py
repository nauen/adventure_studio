from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from replay_professor_player_files import run


class ProfessorPlayerFilesTest(unittest.TestCase):
    def test_exact_native_voice_and_separate_test_oracles(self):
        for changed in (False, True):
            with self.subTest(changed=changed), TemporaryDirectory() as work:
                root = Path(work)
                original = {"tentacle.000": b"Index", "tentacle.001": b"Rooms",
                            "tentacle.sou": b"Recorded voices"}
                digests = {name: sha256(payload).hexdigest() for name, payload in original.items()}
                (root / "browser-professor-voice.json").write_text(json.dumps({
                    "passed": True, "linked_sha256": digests,
                }))
                archive = root / "adventure.zip"
                resources = original | ({"tentacle.sou": b"Changed speech"} if changed else {})
                with ZipFile(archive, "w") as data:
                    for name, payload in (resources | {"project.json": b"Model",
                                                      "game-goal.json": b"Goal"}).items():
                        data.writestr(name, payload)
                digest = sha256(archive.read_bytes()).hexdigest()
                out = root / "test-output"
                with patch("replay_professor_player_files.play_professor", return_value={
                    "passed": True, "uninterrupted_ending_exit_code": 0, "loaded_ending_exit_code": 0,
                    "office_native_voice": {"normal": {"audio_peak": 0.13}},
                }) as engine:
                    if changed:
                        with self.assertRaisesRegex(ValueError, "speech differs"):
                            run(root, digest, out)
                        engine.assert_not_called()
                        continue
                    run(root, digest, out)
                    player, _ = engine.call_args.args
                    self.assertEqual({p.name: p.read_bytes() for p in player.iterdir()}, original)
                    for key in ("professor_project_path", "professor_goal_path"):
                        self.assertEqual(engine.call_args.kwargs[key].parent, out / "evidence")
                    self.assertEqual(json.loads((out / "professor-player-files.json").read_text())[
                        "normal"]["audio_peak"], 0.13)
