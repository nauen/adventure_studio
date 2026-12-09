"""Native replay of available, disabled and empty screen points."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run as play_station
from queued_game_actions_scenario import LINKED
from replay_station_cue_capture import ROOF, VERBS
from station_active_screen_action_scenario import EMPTY, HIT, READY


def observe(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def move(point):
        subprocess.run(["xdotool", "mousemove", str(point[0]), str(point[1])], check=True, timeout=5)

    def act(verb, panel="status"):
        _click(*(VERBS[verb]))
        time.sleep(.25)
        move(PANELS[panel][2])
        time.sleep(.15)
        _click(*PANELS[panel][2])

    def expect_color(label, rgb):
        rgb = tuple(bytes.fromhex(rgb[1:]))
        until = time.monotonic() + 14
        while time.monotonic() < until:
            shot = frame()
            if close_rgb(shot.getpixel(ROOF), rgb, 10):
                shot.save(output / (label + ".png"))
                return
            time.sleep(.06)
        shot.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native mouse sample was not observed: {label}")

    def sample(label, point, result):
        act("Pull")
        move(point)  # Deliberately never click this point.
        expect_color(label + "-sampled", READY)
        act("Open", "alarm")
        expect_color(label, result)

    time.sleep(2)
    # First capture a positive ID. Disabled and blank must then overwrite it.
    sample("enabled-verb", VERBS["LookAt"], HIT)
    act("Close")
    time.sleep(1.5)
    sample("same-point-disabled", VERBS["LookAt"], EMPTY)
    act("Open")
    time.sleep(1.5)
    sample("enabled-again", VERBS["LookAt"], HIT)
    sample("blank-point", (216, 206), EMPTY)
    return {"hit": True, "disabled_zero": True, "blank_zero": True, "re_enabled_hit": True}


def run(output):
    meta = json.loads((output / "browser-screen-action-value.json").read_text())
    archive, saved, desktop = (output / name for name in ("adventure.zip", "screen-action.studio.json", "desktop.zip"))
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    result = play_station(game, output / "screen-action", game / "project.json",
                          service_check_only=True, service_observer=observe)
    assert result["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-screen-action-value.json").write_text(json.dumps({
        **meta, **result["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
