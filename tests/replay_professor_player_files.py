"""Distribution prep: replay actual native speech with only game binaries installed."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_dialogue_probe import run as play_professor
from replay_professor_native_voice import office_voice
from replay_station_player_files import REQUIRED, VOICE, stage_player_files


def run(browser, expected_sha, output):
    report = json.loads((browser / "browser-professor-voice.json").read_text())
    if not report["passed"] or set(report["linked_sha256"]) != set((*REQUIRED, VOICE)):
        raise ValueError("A verified Professor Studio export with recorded speech is required")
    player, evidence, digests = stage_player_files(browser / "adventure.zip", expected_sha, output)
    if digests != report["linked_sha256"]:
        raise ValueError("The installed Professor game or its native speech differs from the Studio export")
    outcome = play_professor(
        player, output / "replay", professor=True, professor_notebook=True, professor_added_route=True,
        professor_project_path=evidence / "project.json", professor_goal_path=evidence / "game-goal.json",
        bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
        professor_office_observer=office_voice,
    )
    codes = [outcome.get("uninterrupted_ending_exit_code"), outcome.get("loaded_ending_exit_code")]
    result = outcome.get("office_native_voice")
    assert outcome["passed"] and codes == [0, 0] and result is not None
    assert digests == {path.name: sha256(path.read_bytes()).hexdigest() for path in player.iterdir()}
    (output / "professor-player-files.json").write_text(json.dumps({
        "passed": True, "source_zip": expected_sha, "player_files": digests,
        "ending_exit_codes": codes, **result,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
