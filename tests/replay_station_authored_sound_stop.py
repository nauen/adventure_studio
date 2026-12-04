"""Measure explicit stop against natural expiry of the same regular Studio cue."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import subprocess
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.scumm_station_probe import WINDOW_CLICK, _click, run as play_station
from replay_station_authored_actor_presence import actor_then_sound
from replay_station_authored_assigned_walkbox import after_alarm, before_alarm
from replay_station_authored_sound_condition import cue_signal
from station_native_sound_stop_contract import compare_runtime


PULL = (399, 552)
CLOSE = (232, 565)


def explicit_stop(output, process):
    regressions = actor_then_sound(output, process)
    pcm = output/"station-alarm.raw"

    def invoke(verb):
        _click(*verb)
        time.sleep(.25)
        _click(*WINDOW_CLICK)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def wait_for(pred, budget, stable=0):
        deadline = time.monotonic() + budget
        first = None
        peak = 0.0
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("ScummVM exited during the Stop Sound observation")
            now = time.monotonic()
            tone = cue_signal(pcm)
            peak = max(peak, tone)
            if pred(tone):
                first = now if first is None else first
                if now-first >= stable:
                    return first
            else:
                first = None
            time.sleep(.045)
        raise AssertionError(f"The expected audio transition was not observed in {budget}s; peak={peak:.3f}")

    print("Observe the unmodified cue through natural expiry", flush=True)
    invoke(PULL)
    natural_started = wait_for(lambda value: value > .34, 8)
    natural_end = wait_for(lambda value: value < .08, 12, stable=.36)

    invoke(PULL)
    active = wait_for(lambda value: value > .34, 8)
    time.sleep(.35)
    assert cue_signal(pcm) > .34
    requested = time.monotonic()
    invoke(CLOSE)
    stopped = wait_for(lambda value: value < .08, 2, stable=.36)
    invoke(PULL)
    restarted = wait_for(lambda value: value > .34, 8)
    assert restarted > stopped
    invoke(CLOSE)
    wait_for(lambda value: value < .08, 2, stable=.36)
    return {"previous": regressions, **compare_runtime(
        natural_end-natural_started, requested-active, stopped-active, True, True, True)}


def run(evidence):
    browser = json.loads((evidence/"browser-native-sound-stop.json").read_text())
    saved = evidence/"station-native-sound-stop.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    story, raw = parse_studio_project(saved.read_text())
    game = evidence/"game"
    game.mkdir()
    with ZipFile(evidence/"adventure.zip") as bundle:
        assert parse_document(bundle.read("project.json").decode()) == parse_document(compose_story_project(story, raw))
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game/name).write_bytes(bundle.read(name))
    linked = {name: sha256((game/name).read_bytes()).hexdigest()
              for name in ("tentacle.000", "tentacle.001")}
    assert linked == browser["linked_sha256"]
    result = play_station(game, evidence/"gameplay", game/"project.json",
                          service_observer=before_alarm, post_alarm_observer=after_alarm,
                          airlock_pacing_observer=explicit_stop)
    ending_codes = [result.get("normal_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and ending_codes == [0, 0]
    (evidence/"native-sound-stop.json").write_text(json.dumps({
        "passed": True, "linked_sha256": linked, "ending_exit_codes": ending_codes,
        "sound_stop": result["airlock_pacing_observation"],
    }, indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
