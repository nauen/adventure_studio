"""Compare the live text to native, known literal text without font assumptions."""
import os
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click
from replay_station_cue_capture import VERBS

NOTICE = (388, 277, 829, 342)


def observe_live_state_notice(output, process):
    def region():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(NOTICE)

    def act(verb):
        _click(*VERBS[verb])
        time.sleep(.25)
        x, y = PANELS["status"][2]
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(predicate, desc, timeout=12):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            area = region()
            if predicate(area):
                return area
            time.sleep(.045)
        area.save(output / (desc + "-missing.png"))
        raise AssertionError(desc)

    def read(verb, label):
        before = region()
        act(verb)

        def mask(area):
            return ImageChops.difference(area, before).convert("L").point(lambda x: 255 if x >= 35 else 0)

        visible = await_frame(lambda area: mask(area).histogram()[255] > 170, label)
        visible.save(output / (label + ".png"))
        await_frame(lambda area: mask(area).histogram()[255] < 20, label + "-clear")
        return visible

    time.sleep(2)
    proofs = []
    for control, label in (("Open", "positive-37"), ("Close", "negative-2")):
        act(control)
        time.sleep(1.7)
        literal = read("LookAt", label + "-literal")
        actual = read("Pull", label + "-live")
        assert ImageChops.difference(literal, actual).getbbox() is None, label
        proofs.append(actual)
    assert ImageChops.difference(*proofs).getbbox() is not None, "A constant message is not a live value"
    return {"positive_matches_literal": True, "negative_matches_literal": True, "literal_percent_preserved": True}
