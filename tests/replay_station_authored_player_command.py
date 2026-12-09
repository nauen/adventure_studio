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
