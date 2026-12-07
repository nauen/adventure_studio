"""Replay exact Chrome exports and isolate the room eviction priority in stock ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from calibrate_v6_room_eviction_priority import observe


LINKED = ("project.json", "tentacle.000", "tentacle.001")


def run(exports, output):
    reports = {}
    evidence = json.loads((exports / "browser-v6-room-priority.json").read_text())
    for case in ("control", "marked"):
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
                              post_alarm_observer=observe,
                              post_alarm_check_only=True)
        assert result["post_alarm_check_passed"]
        reports[case] = result["post_alarm_observation"] | {"archive_sha256": browser["archive_sha256"]}
    control, marked = reports["control"], reports["marked"]
    for field in ("preloaded", "pressure_bytes", "service_pixel"):
        assert marked[field] == control[field], (field, reports)
    older, target = control["preloaded"]
    assert control["eviction_order"] == [older, target], control
    assert marked["eviction_order"] == [target, older], marked
    game = output / "marked" / "game"
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    assert regression["native_checkpoint_unchanged"]
    (output / "native-room-priority.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "cases": reports,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
