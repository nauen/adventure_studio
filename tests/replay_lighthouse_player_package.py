"""Play the exact player-only Lighthouse download; keep QA assets elsewhere."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run


def play(browser, output):
    report = json.loads((browser / "browser-lighthouse-player-package.json").read_text())
    archive = browser / "player.zip"
    digest = sha256(archive.read_bytes()).hexdigest()
    assert report["passed"] and digest == report["player_zip_sha256"]
    assert archive.read_bytes() == (browser / "player-repeat.zip").read_bytes()
    player, observer = output / "player", output / "observer"
    player.mkdir(parents=True)
    observer.mkdir()
    with ZipFile(archive) as bundled, ZipFile(browser / "development.zip") as qa:
        game = {"tentacle.000", "tentacle.001"}
        if "tentacle.sou" in bundled.namelist():
            game.add("tentacle.sou")
        assert sorted(bundled.namelist()) == sorted({"README.txt", *game})
        for name in game:
            data = bundled.read(name)
            assert sha256(data).hexdigest() == report["linked_sha256"][name]
            assert qa.read(name) == data
            (player / name).write_bytes(data)
            (observer / name).write_bytes(data)
        for name in ("project.json", "story.json", "game-goal.json"):
            (observer / name).write_bytes(qa.read(name))

    outcome = run(observer, output / "gameplay", runtime_directory=player,
                  reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                  bound_actor_region=(192, 184, 832, 472))
    assert outcome["passed"] and outcome["native_loaded_continued_to_end"]
    assert outcome["uninterrupted_native_ending_exit_code"] == outcome["loaded_native_ending_exit_code"] == 0
    assert {file.name for file in player.iterdir()} == game
    (output / "native-lighthouse-player-package.json").write_text(json.dumps({
        "passed": True, "player_zip_sha256": digest, "linked_sha256": report["linked_sha256"],
        "both_endings_passed": True, "save_and_loaded_ending": True, "experimental_game_id": "tentacle",
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(Path(sys.argv[1]), Path(sys.argv[2]))
