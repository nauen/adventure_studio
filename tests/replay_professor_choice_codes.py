"""Replay the exact Studio archive; confirm choices, fallback, load and both ends."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_professor
from replay_professor_dynamic_list_index import observe_dynamic_list


def run(browser, output):
    report = json.loads((browser / "browser-professor-choice.json").read_text())
    project, archive = browser / "professor-choice.studio.json", browser / "adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("project.json", "tentacle.000", "tentacle.001")} == report["linked_sha256"]
    values = observe_dynamic_list(game, output / "choice-save", "choice")
    result = play_professor(game, output / "both-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    assert result["passed"] and result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    (output / "native-professor-choice.json").write_text(json.dumps({
        **report, **values, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
