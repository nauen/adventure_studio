"""Use the exact Chrome exports and physically observe the first costume load."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from calibrate_v6_costume_preload import observe


LINKED = ("project.json", "tentacle.000", "tentacle.001")


def run(exports, output):
    results = {}
    evidence = json.loads((exports / "browser-v6-costume-preload.json").read_text())
    for case in ("cold", "prepared"):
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
        known = results.get("cold", {}).get("target")
        outcome = play_station(game, output / case / "trace", game / "project.json",
                               post_alarm_observer=partial(observe, warm=case == "prepared", target=known),
                               post_alarm_check_only=True)
        assert outcome["post_alarm_check_passed"]
        results[case] = outcome["post_alarm_observation"] | {"archive_sha256": proof["archive_sha256"]}
    cold, warm = results["cold"], results["prepared"]
    target = cold["target"]
    assert warm["target"] == target
    assert target not in cold["prepared"] and cold["changed"].count(target) == 1, cold
    assert warm["prepared"].count(target) == 1 and target not in warm["changed"], warm
    game = output / "prepared" / "game"
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    assert regression["native_checkpoint_unchanged"]
    (output / "native-costume-preload.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "cases": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
