"""Measure physical cache behavior and subsequently start the same gamewide cue."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import PANELS, run as station
from test_v6_room_retention_trace import PRESSURE_ALLOCATION, PRESSURE_FINISHED, room_retention_events

SCRIPT_EVENT = re.compile(r"(loadResource|nukeResource)\(Script,\s*(\d+)\)")


def witness(output, process):
    trace = output / "scummvm.log"

    def log():
        return trace.read_text(errors="replace")

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
              "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
              "sleep", ".15", "click", "1", "mousemove", "10", "10"], timeout=8)

    def wait(predicate, start, timeout=16):
        limit = time.monotonic() + timeout
        while process.poll() is None and time.monotonic() < limit:
            segment = log()[start:]
            if predicate(segment):
                return segment
            time.sleep(.12)
        raise AssertionError(f"Expected script cache trace was absent: {log()[start:][-2200:]}")

    def pressured(segment):
        waves = [m for m in PRESSURE_ALLOCATION.finditer(segment) if int(m[2]) >= 600_000]
        return len(waves) == 2 and PRESSURE_FINISHED in segment[waves[1].end():]

    start = len(log())
    click(414, 562)  # Pull: prepare, first pressure, release, second pressure.
    before = wait(pressured, start, timeout=33)
    matches = [m for m in PRESSURE_ALLOCATION.finditer(before) if int(m[2]) >= 600_000]
    initial = {int(i) for action, i in SCRIPT_EVENT.findall(before[:matches[0].start()]) if action == "loadResource"}
    previous = {int(i) for action, i in SCRIPT_EVENT.findall(log()[:start]) if action == "loadResource"}
    eligible = initial - previous
    check_start = len(log())
    click(337, 534)  # Look At: cue has not run, no signal.
    time.sleep(1.0)
    assert "triggerSound #" not in log()[check_start:], "Preload ran the authored cue"
    open_start = len(log())
    click(225, 534)  # Open: explicitly starts the cue.
    reloaded = wait(lambda s: any(action == "loadResource" and int(i) in eligible
                                  for action, i in SCRIPT_EVENT.findall(s)), open_start)
    target, = {int(i) for action, i in SCRIPT_EVENT.findall(reloaded)
               if action == "loadResource" and int(i) in eligible}
    report = room_retention_events(before, reloaded, target, protected=True, resource="Script")
    after_start = len(log())
    click(337, 534)  # Look At: game value written by the actual cue now plays the signal.
    wait(lambda s: "triggerSound #" in s, after_start)
    return report | {"script_id": target, "started_on_preload": False, "started_when_called": True}


def run(output):
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()
    browser = json.loads((output / "browser-script-cache-report.json").read_text())
    archive, saved = output / "adventure.zip", output / "script-cache.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001", "project.json")
    with ZipFile(archive) as linked:
        for name in (*names, "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in names}
    assert hashes == browser["linked_sha256"]
    proof = station(game, output / "cache-trace", game / "project.json",
                    post_alarm_observer=witness, post_alarm_check_only=True)
    assert proof["post_alarm_check_passed"]
    played = station(game, output / "both-endings", game / "project.json")
    assert played["passed"] and played["native_both_endings_same_visible_consequence"]
    assert played["native_checkpoint_unchanged"]
    (output / "native-script-cache-report.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "linked_sha256": hashes,
        **proof["post_alarm_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
