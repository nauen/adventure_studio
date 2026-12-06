"""Measure the authored 601-second Station window in unchanged ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station

FILES = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json")


def play(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-timed-window.studio.json"
    report = json.loads((browser / "browser-timed-window.json").read_text())
    assert report["passed"] and report["duration"] == 601
    assert sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in FILES:
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in FILES[:2]} == report["linked_sha256"]
    # Stock SCUMM v6 opcode push signed word 601, then delaySeconds.
    # This proves that a measured timeout near 601 was not clamped to 600.
    operand = bytes.fromhex("01 59 02 b1")
    data = (game / "tentacle.001").read_bytes()
    decoded = data.translate(bytes(b ^ 0x69 for b in range(256)))
    assert operand in decoded, "The exact exported game lacks pushWord(601); delaySeconds"
    stock = play_station(game, output / "scummvm", game / "project.json",
                         window_timeout_only_seconds=report["duration"])
    assert stock["window_timeout_only_passed"] and stock["native_late_hatch_denied_and_alarm_visible"]
    (output / "native-timed-window.json").write_text(json.dumps({
        **report, "stock_timer_seconds": stock["native_window_elapsed_seconds"],
        "did_not_restart": stock["native_window_did_not_restart_while_active"],
        "late_hatch_denied": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    play(*map(Path, sys.argv[1:]))
