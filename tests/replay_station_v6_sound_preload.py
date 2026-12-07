"""Prove a real native load before first use, versus the same cold sound."""
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import iter_unpack
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_device_sound_probe import _tone_energy
from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station


LOAD = re.compile(r"loadResource\(Sound,\s*(\d+)\)")
TRIGGER = re.compile(r"triggerSound #([0-9]+)")
RETURNED = "runScript(Global-16) from 18-"
RATE = 44100


def peak_tone(path, offset):
    """Report the 1250 Hz share of valid time windows in the SDL disk sink."""
    end = path.stat().st_size
    with path.open("rb") as stream:
        stream.seek(offset)
        chunk = stream.read((end - offset) // 4 * 4)
    mono = [left for left, _ in iter_unpack("<hh", chunk)]
    width = RATE // 6
    best = 0.0
    for start in range(0, len(mono) - width + 1, width // 2):
        window = mono[start:start + width]
        energy = sum(x*x for x in window)
        if energy < width * 128**2:
            continue
        peak = max(_tone_energy(window, RATE, hz) for hz in range(1226, 1275, 4))
        best = max(best, peak * 2 / (width * energy))
    return best


def observe(output, process, cold_reference=None):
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
        until = time.monotonic() + 8
        while time.monotonic() < until:
            if process.poll() is not None:
                raise RuntimeError("The stock game exited during the sound observation")
            log = snapshot()[offset:]
            if predicate(log):
                return log
            time.sleep(.075)
        raise AssertionError(f"{failure}: {snapshot()[offset:][-1400:]}")

    assert pcm.is_file(), "Stock playback must capture PCM"
    audio_start = pcm.stat().st_size // 4 * 4
    started = time.monotonic()
    prep = pull("alarm")
    wait(prep, lambda log: RETURNED in log, "Prepare input did not dispatch")
    if cold_reference is None:
        # The sentence marker appears when the verb is dispatched. The
        # authored one-second wait can still precede the actual preload.
        wait(prep, lambda log: bool(LOAD.search(log)), "Prepare did not physically load a sound")
    else:
        # The same on-screen verb runs the same wait but performs no preload.
        time.sleep(max(0.0, cold_reference - (time.monotonic() - started)))
    preparation_seconds = time.monotonic() - started
    prepare_peak = peak_tone(pcm, audio_start)
    audio_start = pcm.stat().st_size // 4 * 4
    play_input = pull("status")

    def hearing(log):
        return bool(TRIGGER.search(log)) and peak_tone(pcm, audio_start) > .3

    after_input = wait(play_input, hearing, "The new authored tone was not audible")
    playback_click = after_input.index("DEBUG: Area=2 cmd=0 button=1")
    log = snapshot()
    # The verb-strip key is not the click that starts the prepared sound.
    # Split the trace at the real hotspot input in both exports.
    first_use = play_input + playback_click
    prepare_log, playback_log = log[prep:first_use], log[first_use:]
    return {"startup_loads": LOAD.findall(log[:prep]),
            "prepare_loads": LOAD.findall(prepare_log), "prepare_triggers": TRIGGER.findall(prepare_log),
            "preparation_seconds": preparation_seconds, "prepare_tone_peak": prepare_peak,
            "play_loads": LOAD.findall(playback_log), "play_triggers": TRIGGER.findall(playback_log),
            "play_tone_peak": peak_tone(pcm, audio_start)}


def run(browser, output):
    evidence = json.loads((browser / "browser-v6-sound-preload.json").read_text())
    variants = {}
    for mode in ("preload", "cold"):
        data = evidence[mode]
        archive = browser / f"{mode}.zip"
        saved = browser / f"{mode}.studio.json"
        assert sha256(archive.read_bytes()).hexdigest() == data["archive_sha256"]
        assert sha256(saved.read_bytes()).hexdigest() == data["project_sha256"]
        game = output / mode / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive) as linked:
            for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
                (game / name).write_bytes(linked.read(name))
        assert {name: sha256((game / name).read_bytes()).hexdigest()
                for name in ("tentacle.000", "tentacle.001")} == data["linked_sha256"]
        cold_reference = variants["preload"]["preparation_seconds"] if mode == "cold" else None
        result = play_station(game, output / mode / "trace", game / "project.json", service_check_only=True,
                              service_observer=lambda folder, player: observe(folder, player, cold_reference))
        assert result["service_check_passed"]
        variants[mode] = result["service_observation"]
        (output / "native-preload-observations.json").write_text(json.dumps(variants, indent=2) + "\n")

    warm, cold = variants["preload"], variants["cold"]
    resource, = set(warm["play_triggers"])
    assert set(cold["play_triggers"]) == {resource}, (warm, cold)
    for result in variants.values():
        assert resource not in result["startup_loads"] and not result["prepare_triggers"], result
        assert result["prepare_tone_peak"] < .08 and result["play_tone_peak"] > .3, result
    assert warm["prepare_loads"].count(resource) == 1 and resource not in warm["play_loads"], warm
    assert resource not in cold["prepare_loads"] and cold["play_loads"].count(resource) == 1, cold
    game = output / "preload" / "game"
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    (output / "native-v6-sound-preload.json").write_text(json.dumps({
        "passed": True, "resource_id": int(resource), "tests": variants, "browser": evidence,
        "both_endings_passed": True, "checkpoint_unchanged": regression["native_checkpoint_unchanged"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
