"""Observer for a queued click without a second input from the test driver."""
import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb
from queued_game_actions_scenario import FAR_MARKER
from replay_station_cue_capture import ROOF, VERBS
from replay_station_v6_queued_game_actions import FAR_PIXEL

ARMED_RGB = (190, 132, 59)


def observe_authored_player_command(output, process):
    def await_frame(label, condition, timeout=12):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            assert process.poll() is None, "ScummVM stopped"
            view = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if condition(view):
                view.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.035)
        view.save(output / (label + "-missing.png"))
        raise AssertionError(label)

    # This is the only player's action. Clicking the distant door here
    # would produce the effect without the authored queue step.
    _click(*VERBS["Close"])
    time.sleep(.25)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    started = await_frame("authored-queue-armed",
                          lambda f: close_rgb(f.getpixel(ROOF), ARMED_RGB, 10)
                          and not close_rgb(f.getpixel(FAR_PIXEL), FAR_MARKER, 10))
    reached = await_frame("authored-callback-after-walking",
                          lambda f: close_rgb(f.getpixel(FAR_PIXEL), FAR_MARKER, 10))
    assert reached - started > 1, "The distant object routine was called directly"
    return {"clicks": 1, "scheduled_door_action_completed": True,
            "seconds_before_door_effect": reached - started}


def run(output):
    import json
    from zipfile import ZipFile

    from adventure_studio.scumm_station_probe import run as play_station
    from queued_game_actions_scenario import LINKED
    from replay_station_v6_queued_game_actions import digest

    meta = json.loads((output / "browser-authored-player-command.json").read_text())
    archive, saved, desktop = (output / n for n in ("adventure.zip", "command.studio.json", "desktop.zip"))
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    detail = play_station(game, output / "authored-command", game / "project.json",
                          service_check_only=True, service_observer=observe_authored_player_command)
    assert detail["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-authored-player-command.json").write_text(json.dumps({
        **meta, **detail["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    from pathlib import Path
    import sys

    run(Path(sys.argv[1]))
