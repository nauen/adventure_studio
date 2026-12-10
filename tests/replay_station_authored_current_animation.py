"""Replay a native animation rule without inferring the slot from one sprite."""
import os
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb
from replay_station_authored_animation_marker import click
from station_animation_marker_fixture import FRAME_COLORS, NEUTRAL_COLOR, RESULT_COLORS


def witness(output, proc):
    panel = PANELS["status"][2]
    screen = os.environ["DISPLAY"]
    ceiling, sprite = (400, 192), (640, 400)
    close, open_verb, pull, look = (232, 565), (230, 534), (402, 563), (337, 534)
    observed = {}

    def press(verb):
        click(verb)
        click(panel)

    def await_color(label, point, rgb):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            assert proc.poll() is None
            frame = ImageGrab.grab(xdisplay=screen)
            seen = frame.getpixel(point)
            if close_rgb(seen, rgb, 12):
                observed[label] = seen
                frame.save(output / (label + ".png"))
                return
            time.sleep(.045)
        raise AssertionError(f"Native current animation missing: {label}; observed {seen}")

    press(close)
    await_color("standing", ceiling, RESULT_COLORS[0])
    press(open_verb)
    await_color("gesture-started", ceiling, NEUTRAL_COLOR)
    await_color("first-costume-cell", sprite, FRAME_COLORS[0])
    press(close)
    await_color("first-cell-matches-gesture", ceiling, RESULT_COLORS[1])
    await_color("last-costume-cell", sprite, FRAME_COLORS[2])
    press(look)
    await_color("last-cell-ceiling-reset", ceiling, NEUTRAL_COLOR)
    press(close)
    await_color("last-cell-still-matches", ceiling, RESULT_COLORS[1])
    press(pull)
    await_color("stand-reselected", ceiling, NEUTRAL_COLOR)
    press(close)
    await_color("different-slot-no-longer-matches", ceiling, RESULT_COLORS[0])
    return observed
