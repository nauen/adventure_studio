"""Use native resource pressure to distinguish locked from unprotected sound."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from replay_station_v6_sound_preload import peak_tone


TRACE = re.compile(r"(loadResource|nukeResource|_res->createResource)\(Sound,\s*(\d+)(?:,\s*(\d+))?\)")
TRIGGER = re.compile(r"triggerSound #([0-9]+)")
PRESSURE_END = "Expired resources, mem"


def observe(output, process):
    trace = output / "scummvm.log"
    pcm = output / "station-alarm.raw"

    def snapshot():
        return trace.read_text(errors="replace")

    def pull(panel):
        offset = len(snapshot())
        _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
              "sleep", ".20", "mousemove", *map(str, PANELS[panel][2]),
              "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "10", "10"], timeout=8)
        return offset

    def wait(offset, predicate, failure):
        until = time.monotonic() + 10
        while time.monotonic() < until:
            if process.poll() is not None:
                raise RuntimeError("The stock game exited during the pressure test")
            log = snapshot()[offset:]
            if predicate(log):
                return log
            time.sleep(.075)
        raise AssertionError(f"{failure}: {snapshot()[offset:][-1700:]}")

    def pressure(log):
        return next((m for m in TRACE.finditer(log) if m[1] == "_res->createResource"
                     and m[3] and int(m[3]) >= 600_000), None)

    assert pcm.is_file(), "Stock playback must capture audio"
    quiet = pcm.stat().st_size // 4 * 4
    first = pull("alarm")
    wait(first, lambda log: (event := pressure(log)) and PRESSURE_END in log[event.end():],
         "First pressure wave did not finish in the stock allocator")
    second = pull("status")
    first_log = snapshot()[first:second]
    quiet_peak = peak_tone(pcm, quiet)
    audio = pcm.stat().st_size // 4 * 4
    second_log = wait(second, lambda log: bool(TRIGGER.search(log)) and peak_tone(pcm, audio) > .3,
                      "The test tone did not play after the second wave")
    first_wave, second_wave = pressure(first_log), pressure(second_log)
    assert first_wave is not None and second_wave is not None
    target, = set(TRIGGER.findall(second_log))
    assert not TRIGGER.findall(first_log) and quiet_peak < .08
    assert target not in {m[2] for m in TRACE.finditer(snapshot()[:first]) if m[1] == "loadResource"}
    assert len({first_wave[2], second_wave[2], target}) == 3
    assert PRESSURE_END in second_log[second_wave.end():]
    assert any((m[1], m[2]) == ("loadResource", target) for m in TRACE.finditer(first_log[:first_wave.start()]))
    audible_at = TRIGGER.search(second_log).start()
    assert second_wave.end() < audible_at
    def times(operation, text, base=0):
        return [base + m.start() for m in TRACE.finditer(text) if (m[1], m[2]) == (operation, target)]

    return {
        "target": target,
        "wave_ids": [first_wave[2], second_wave[2]],
        "wave_bytes": [int(first_wave[3]), int(second_wave[3])],
        "preparation_evictions": times("nukeResource", first_log[:first_wave.start()]),
        "first_wave_evictions": times("nukeResource", first_log[first_wave.start():], first_wave.start()),
        "unlock_before_pressure_evictions": times("nukeResource", second_log[:second_wave.start()]),
        "second_wave_evictions": times("nukeResource", second_log[second_wave.start():audible_at], second_wave.start()),
        "restart_loads": times("loadResource", second_log[audible_at:], audible_at),
        "quiet_peak": quiet_peak,
        "play_peak": peak_tone(pcm, audio),
    }


def run(browser, output, regression=True):
    results = {}
    for case in ("locked", "unprotected"):
        path = browser / f"{case}.zip"
        game = output / case / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(path) as linked:
            for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
                (game / name).write_bytes(linked.read(name))
        result = play_station(game, output / case / "trace", game / "project.json",
                              service_check_only=True, service_observer=observe)
        assert result["service_check_passed"]
        results[case] = result["service_observation"] | {"archive_sha256": sha256(path.read_bytes()).hexdigest()}
    (output / "native-retention-observations.json").write_text(json.dumps(results, indent=2) + "\n")

    guarded, exposed = results["locked"], results["unprotected"]
    assert guarded["target"] == exposed["target"] and guarded["wave_ids"] == exposed["wave_ids"]
    for proof in results.values():
        assert not proof["preparation_evictions"] and not proof["unlock_before_pressure_evictions"], proof
        assert len(proof["restart_loads"]) == 1 and proof["play_peak"] > .3, proof
    assert not guarded["first_wave_evictions"] and len(guarded["second_wave_evictions"]) == 1, guarded
    assert len(exposed["first_wave_evictions"]) == 1 and not exposed["second_wave_evictions"], exposed
    if regression:
        game = output / "locked" / "game"
        previous = play_station(game, output / "both-endings", game / "project.json")
        assert previous["passed"] and previous["native_both_endings_same_visible_consequence"]
        assert previous["native_checkpoint_unchanged"]
    (output / "native-v6-sound-retention.json").write_text(
        json.dumps({"passed": True, "both_endings_passed": regression, "observations": results}, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]), regression="--pressure-only" not in sys.argv[3:])
