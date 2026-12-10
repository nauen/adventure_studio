"""Research only: test native queued save/load and its following music flag."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step
from station_checkpoint_music_policy_scenario import PANEL, ROOM, SLOTS, input_project, observe


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, actions = input_project()
    assert len(actions) == 4
    for operation, slot, verb in zip(("save", "load", "save", "load"),
                                     (SLOTS[0], SLOTS[0], SLOTS[1], SLOTS[1]), actions):
        raw = append_sequence_step(raw, ROOM, PANEL, verb,
                                   "Zwischenstand sichern" if operation == "save" else "Zwischenstand laden",
                                   None, None, None, slot)
    original = scumm_toolchain.inject_interaction_sequences
    counts = {}

    def add_native_options(source, room, *args, **kwargs):
        result = original(source, room, *args, **kwargs)
        if room != ROOM:
            return result
        for slot, save_sound in zip(SLOTS, (1, 0)):
            for operation in (1, 2):
                call = f"saveLoadThing({operation},{slot});"
                assert result.count(call) == 1, (call, result.count(call))
                result = result.replace(call, call + f" saveSound({save_sound});")
                counts[call] = save_sound
        (output / "service-experimental.scc").write_text(result)
        return result

    # This temporary native source experiment does not claim Studio access.
    # It selects whether a normal UI field is worth implementing at all.
    with patch.object(scumm_toolchain, "inject_interaction_sequences", add_native_options):
        archive = export_native_project(raw, upstream, output / "contrast.zip", story_raw=story)
    assert len(counts) == 4
    game = output / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            content = linked.read(name)
            (game / name).write_bytes(content)
            hashes[name] = sha256(content).hexdigest()
    report = play_station(game, output / "contrast", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "native-checkpoint-music-policy-research.json").write_text(json.dumps({
        "ordinary_studio_author_path": False, "native_flag_after_request": counts, "sha256": hashes,
        "stock_service_observation": report["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
