"""Replay the exact browser room-protection archives in unmodified ScummVM."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from calibrate_v6_room_retention import witness


LINKED = ("project.json", "tentacle.000", "tentacle.001")


def run(exports, output):
    reports = {}
    evidence = json.loads((exports / "browser-v6-room-retention.json").read_text())
    for case in ("unprotected", "locked"):
        browser = evidence[case]
        archive = exports / f"{case}.zip"
        assert sha256(archive.read_bytes()).hexdigest() == browser["archive_sha256"]
        assert sha256((exports / f"{case}.studio.json").read_bytes()).hexdigest() == browser["project_sha256"]
        game = output / case / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive) as linked:
            for name in (*LINKED, "game-goal.json"):
                (game / name).write_bytes(linked.read(name))
        assert {name: sha256((game / name).read_bytes()).hexdigest() for name in LINKED} == browser["linked_sha256"]
        result = play_station(game, output / case / "trace", game / "project.json",
                              post_alarm_observer=partial(witness, protected=case == "locked"),
                              post_alarm_check_only=True)
        assert result["post_alarm_check_passed"]
        reports[case] = result["post_alarm_observation"] | {"archive_sha256": browser["archive_sha256"]}
    fields = ("target", "pressure_ids", "pressure_bytes", "service_pixel", "reactor_pixel")
    assert [reports["locked"][key] for key in fields] == [reports["unprotected"][key] for key in fields]
    game = output / "locked" / "game"
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    assert regression["native_checkpoint_unchanged"]
    (output / "native-room-retention.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "cases": reports,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
