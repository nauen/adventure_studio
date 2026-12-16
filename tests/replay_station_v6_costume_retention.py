"""Play the exact browser exports and confirm the changed eviction window."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from calibrate_v6_costume_retention import observe
from replay_station_v6_costume_preload import LINKED


def run(exports, output):
    results = {}
    evidence = json.loads((exports / "browser-v6-costume-retention.json").read_text())
    for case in ("unprotected", "locked"):
        proof = evidence[case]
        archive = exports / f"{case}.zip"
        assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
        assert sha256((exports / f"{case}.studio.json").read_bytes()).hexdigest() == proof["project_sha256"]
        game = output / case / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive) as linked:
            for name in (*LINKED, "game-goal.json"):
                (game / name).write_bytes(linked.read(name))
        assert {name: sha256((game / name).read_bytes()).hexdigest() for name in LINKED} == proof["linked_sha256"]
        outcome = play_station(game, output / case / "trace", game / "project.json",
                               post_alarm_observer=partial(observe, protected=case == "locked"),
                               post_alarm_check_only=True)
        assert outcome["post_alarm_check_passed"]
        results[case] = outcome["post_alarm_observation"] | {"archive_sha256": proof["archive_sha256"]}
    cold, locked = results["unprotected"], results["locked"]
    for field in ("target", "pressure_ids", "pressure_bytes"):
        assert cold[field] == locked[field], field
    game = output / "locked" / "game"
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    assert regression["native_checkpoint_unchanged"]
    (output / "native-costume-retention.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "cases": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
