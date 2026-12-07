"""Distribution prep: replay a verified Studio export without authoring metadata."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station

REQUIRED = ("tentacle.000", "tentacle.001")
VOICE = "tentacle.sou"
EVIDENCE = ("project.json", "game-goal.json")


def stage_player_files(archive, expected_sha, output):
    if sha256(archive.read_bytes()).hexdigest() != expected_sha:
        raise ValueError("The starting ZIP does not match the saved Studio export")
    player, evidence = output / "player", output / "evidence"
    with ZipFile(archive) as zip_file:
        names = zip_file.namelist()
        if len(set(names)) != len(names) or not set(REQUIRED + EVIDENCE).issubset(names):
            raise ValueError("Missing or repeated Studio export data")
        player.mkdir(parents=True)
        evidence.mkdir()
        playable = REQUIRED + ((VOICE,) if VOICE in names else ())
        for name in playable:
            (player / name).write_bytes(zip_file.read(name))
        for name in EVIDENCE:
            (evidence / name).write_bytes(zip_file.read(name))
    return player, evidence, {name: sha256((player / name).read_bytes()).hexdigest() for name in playable}


def run(archive, browser_report, output):
    report = json.loads(browser_report.read_text())
    assert report["passed"]
    player, evidence, digest = stage_player_files(archive, report["archive_sha256"], output)
    assert all(digest[name] == report["linked_sha256"][name] for name in REQUIRED)
    result = play_station(player, output / "replay", evidence / "project.json",
                          manifest_path=evidence / "game-goal.json")
    assert result["passed"] and result["native_both_endings_same_visible_consequence"]
    assert result["native_checkpoint_unchanged"]
    assert digest == {path.name: sha256(path.read_bytes()).hexdigest() for path in player.iterdir()}
    (output / "player-files.json").write_text(json.dumps({
        "passed": True, "source_zip": report["archive_sha256"], "player_files": digest,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
