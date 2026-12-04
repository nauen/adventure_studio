"""Replay the exact browser-linked Lighthouse game, including both click locations."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from lighthouse_movable_lamp_observer import observe


def run(evidence):
    browser = json.loads((evidence / "browser-movable-lamp.json").read_text())
    saved = evidence / "lighthouse-movable-lamp.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    native = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45),
                             bound_actor_region=(192, 184, 832, 472),
                             lantern_observer=observe)
    codes = [native.get("uninterrupted_native_ending_exit_code"),
             native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes == [0, 0]
    (evidence / "native-movable-lamp.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "observations": native["lantern_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
