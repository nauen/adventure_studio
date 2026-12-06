"""Use and restore the 129th browser-authored variable in unchanged ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import PANELS, _click, run as play_station

FILES = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json")


def apply_window_permission(_output, process):
    assert process.poll() is None
    _click(238, 534)  # standard Open verb, unchanged in this game
    _click(*PANELS["status"][2])
    time.sleep(2)  # normal approach to the panel
    return True


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-global-capacity.studio.json"
    report = json.loads((browser / "browser-global-capacity.json").read_text())
    assert report["passed"] and report["author_variables"] == 129
    assert sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in FILES:
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in FILES[:2]} == report["linked_sha256"]
    decoded = (game / "tentacle.000").read_bytes().translate(bytes(b ^ 0x69 for b in range(256)))
    pos = decoded.index(b"MAXS")
    assert decoded[pos+4:pos+8] == (38).to_bytes(4, "big")
    stock_slots = int.from_bytes(decoded[pos+8:pos+10], "little")
    assert stock_slots > 140, "MAXS was not increased past the linker's reserved defaults"
    stock = play_station(game, output / "scummvm", game / "project.json",
                         service_observer=apply_window_permission)
    assert stock["passed"] and stock["native_loaded_timeout_and_retry_succeeded"]
    assert stock["native_both_endings_same_visible_consequence"] and stock["native_checkpoint_unchanged"]
    (output / "native-global-capacity.json").write_text(json.dumps({
        **report, "stock_global_slots": stock_slots, "both_endings_passed": True,
        "checkpoint_unchanged": True, "high_variable_used_after_load": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
