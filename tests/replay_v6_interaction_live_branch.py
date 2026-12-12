"""Measure four paths through an actual Studio export, including Escape."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_dialogue_probe import _click, _run
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from check_v6_named_native_inspection import extract
from gradio_browser_v6_interaction_live_branch import BRANCH, CHANGED, NO, START, YES
from replay_station_cue_capture import VERBS


def observe(output, process):
    log = output / "scummvm.log"
    expected = []

    def press(verb):
        _click(*VERBS[verb])
        time.sleep(.15)
        _click(*PANELS["status"][2])

    def markers():
        assert process.poll() is None, "ScummVM stopped"
        if not log.exists():
            return []
        return re.findall(r"DEBUG: (AS_INTERACT_[A-Z]+)", log.read_text(errors="replace"))

    def wait(marker):
        expected.append(marker)
        until = time.monotonic() + 8
        while time.monotonic() < until:
            seen = markers()
            if seen == expected:
                return
            assert seen == expected[:len(seen)], (expected, seen)
            time.sleep(.08)
        raise AssertionError((expected, markers()))

    for mode, answer in (("normal-no", NO), ("normal-yes", YES),
                         ("escape-before", YES), ("escape-after", NO)):
        press("Pull")
        wait(START)
        if mode in ("normal-yes", "escape-before"):
            press("Close")
            wait(CHANGED)
        if mode != "escape-before":
            wait(BRANCH)
        if mode == "escape-after":
            press("Close")
            wait(CHANGED)
        if mode.startswith("escape"):
            _run(["xdotool", "key", "Escape"])
            time.sleep(.5)
        else:
            time.sleep(3.2)
        press("LookAt")
        wait(answer)
    return {"paths": ["normal-no", "normal-yes", "escape-before", "escape-after"],
            "observed": expected}


def verify(output):
    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")
    witness = play_station(game, output / "branch", game / "project.json",
                           service_check_only=True, service_observer=observe, engine_debug=True)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-interaction-live-branch.json").write_text(json.dumps({
        **witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
