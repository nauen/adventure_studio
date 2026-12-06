"""Prove the stock player does not need the Studio design files in its directory."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run


SOURCE_HASH = "831ade63c4e38ae1649b1b4e509c514698dfcf188b8b61045de0532c1ab6945e"


def play(archive, output):
    if sha256(archive.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Expected the independently sealed Lighthouse export")
    observer = output / "observer"
    player = output / "player"
    for folder in (player, observer):
        folder.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        linked = ["tentacle.000", "tentacle.001"]
        if "tentacle.sou" in bundle.namelist():
            linked.append("tentacle.sou")
        for name in linked:
            data = bundle.read(name)
            (player / name).write_bytes(data)
            (observer / name).write_bytes(data)
        for name in ("project.json", "story.json", "game-goal.json"):
            (observer / name).write_bytes(bundle.read(name))
    outcome = run(observer, output / "gameplay", runtime_directory=player,
                  reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                  bound_actor_region=(192, 184, 832, 472))
    assert outcome["passed"] and outcome["native_loaded_continued_to_end"]
    assert outcome["uninterrupted_native_ending_exit_code"] == outcome["loaded_native_ending_exit_code"] == 0
    assert {f.name for f in player.iterdir()} == set(linked)
    (output / "player-file-proof.json").write_text(json.dumps({
        "passed": True, "source_zip_sha256": SOURCE_HASH,
        "runtime_files": {name: sha256((player / name).read_bytes()).hexdigest() for name in linked},
        "save_and_loaded_ending": True, "experimental_game_id": "tentacle",
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
