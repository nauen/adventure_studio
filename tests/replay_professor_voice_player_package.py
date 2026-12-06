"""Publish the archived Studio voice export and replay it without author files."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_professor
from adventure_studio.studio_export import _publish_game_zip
from replay_professor_native_voice import office_voice

LINKED = ("tentacle.000", "tentacle.001", "tentacle.sou")


def prepare(browser: Path, output: Path):
    report = json.loads((browser / "browser-professor-voice.json").read_text())
    assert report["passed"] and set(report["linked_sha256"]) == set(LINKED)
    observer = output / "observer"
    player = output / "player"
    observer.mkdir(parents=True)
    player.mkdir()
    with ZipFile(browser / "adventure.zip") as studio:
        for name in (*LINKED, "project.json", "story.json", "game-goal.json"):
            (observer / name).write_bytes(studio.read(name))
    for name in LINKED:
        assert sha256((observer / name).read_bytes()).hexdigest() == report["linked_sha256"][name]
    for name in ("player.zip", "player-repeat.zip"):
        _publish_game_zip(observer, "project.json", (observer / "project.json").read_text(),
                          "Professor", output / name, (observer / "story.json").read_text(),
                          include_goal_manifest=True, player_package=True)
    archive = output / "player.zip"
    assert archive.read_bytes() == (output / "player-repeat.zip").read_bytes()
    with ZipFile(archive) as bundled:
        assert sorted(bundled.namelist()) == sorted((*LINKED, "README.txt"))
        for name in LINKED:
            payload = bundled.read(name)
            assert sha256(payload).hexdigest() == report["linked_sha256"][name]
            (player / name).write_bytes(payload)
    return observer, player, {"player_zip_sha256": sha256(archive.read_bytes()).hexdigest(),
                              "linked_sha256": report["linked_sha256"]}


def run(browser: Path, output: Path):
    observer, player, package = prepare(browser, output)
    outcome = play_professor(observer, output / "gameplay", runtime_directory=player,
                             professor=True, professor_notebook=True, professor_added_route=True,
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                             professor_office_observer=office_voice)
    codes = [outcome.get("uninterrupted_ending_exit_code"), outcome.get("loaded_ending_exit_code")]
    assert outcome["passed"] and codes == [0, 0]
    assert {path.name for path in player.iterdir()} == set(LINKED)
    (output / "native-professor-voice-player-package.json").write_text(json.dumps({
        "passed": True, **package, "ending_exit_codes": codes, **outcome["office_native_voice"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
