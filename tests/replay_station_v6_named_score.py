"""Run the exact Studio ZIP in stock ScummVM, focused probe plus both endings."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run
from station_named_score_observer import observe


def replay(browser, output, *, observer=observe):
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((browser/"chrome-named-score.json").read_text())
    project, archive = browser/"saved.studio.json", browser/"adventure.zip"
    assert report["passed"] and report["fresh_reopen_width"] == 430
    assert sha256(project.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name in ("tentacle.000", "tentacle.001"):
        assert sha256((game / name).read_bytes()).hexdigest() == report["linked_sha256"][name]
    scoped = run(game, output/"probe", game/"project.json", service_check_only=True, service_observer=observer)
    assert scoped["service_check_passed"]
    ends = run(game, output/"both-endings", game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output/"native-named-score.json").write_text(json.dumps({
        **report, "proof": scoped["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:3]))
