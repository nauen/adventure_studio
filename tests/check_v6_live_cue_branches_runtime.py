"""Run native branch and reference playthroughs from the exact authored archive."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from check_v6_live_cue_branches import verify
from station_live_cue_branches_runtime import observe_branch_completion


def native(root):
    report = json.loads((root / "browser-live-cue-branches.json").read_text())
    archive = root / "adventure.zip"
    payload = archive.read_bytes()
    assert payload == (root / "desktop.zip").read_bytes()
    assert sha256(payload).hexdigest() == report["archive_sha256"]
    saved = root / "live-cue-branches.studio.json"
    assert sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    game = root / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        verify(linked.read("project.json").decode())
        assert {k: sha256(linked.read(k)).hexdigest() for k in report["linked_sha256"]} == report["linked_sha256"]
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, root / "branch-markers", game / "project.json", service_check_only=True,
                         service_observer=observe_branch_completion, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, root / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (root / "native-live-cue-branches.json").write_text(json.dumps({
        **report, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    native(Path(sys.argv[1]))
