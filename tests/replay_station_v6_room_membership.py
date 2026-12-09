"""Observer for the exact exported room-membership condition, not visibility alone."""
import os
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, _walk_click, close_rgb
from replay_station_cue_capture import FINISH_TEXT, VERBS
from replay_station_room_prop import CONTROL, DESTINATION, LAMP, OPEN_MARKER, SERVICE
from station_room_membership_scenario import QUERY


def observe_membership(output, process):
    def capture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, condition):
        until = time.monotonic() + 14
        while time.monotonic() < until:
            image = capture()
            if condition(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.08)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native room membership not observed: {label}")

    def press(verb):
        _click(*VERBS[verb])
        time.sleep(.25)
        x, y = PANELS["status"][2]
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def verify_query(label, expect_loaded):
        before = capture()
        press(QUERY)

        def difference(frame, key):
            box = FINISH_TEXT[key]
            return sum(ImageChops.difference(before.crop(box), frame.crop(box)).convert("L").histogram()[20:])

        expected, other = ("forty-one", "seven") if expect_loaded else ("seven", "forty-one")
        wait(label, lambda frame: difference(frame, expected) >= 100 and difference(frame, other) < 70)
        wait(label + "-cleared", lambda frame: max(difference(frame, key) for key in FINISH_TEXT) < 45)

    def loaded_lamp(image):
        return sum(close_rgb(pixel, LAMP, 9) for pixel in image.crop(DESTINATION).getdata())

    def room(image, color):
        return close_rgb(image.getpixel((208,224)), color, 8)

    time.sleep(2)
    verify_query("absent-before-placement", False)
    press("Open")
    wait("lamp-placed", lambda image: loaded_lamp(image) > 800
         and close_rgb(image.getpixel((400,192)), OPEN_MARKER, 8))
    verify_query("present-after-placement", True)
    _walk_click(240,400)
    wait("entered-other-room", lambda image: room(image, CONTROL))
    _walk_click(768,400)
    wait("returned-to-service", lambda image: room(image, SERVICE) and loaded_lamp(image) < 10)
    time.sleep(2)
    verify_query("absent-after-reentry", False)
    return {"before": False, "while_loaded": True, "after_reentry": False}
