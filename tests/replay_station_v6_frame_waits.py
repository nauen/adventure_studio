"""Check the real frame-count difference against known literal text."""
import os
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import ITEMS, PANELS, _click
from replay_station_cue_capture import VERBS
PUSH = (410, 534)

NOTICE = (388, 277, 829, 342)


def observe_frame_waits(output, process):
    def region():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(NOTICE)

    def act(verb, panel="status"):
        _click(*(PUSH if verb == "Push" else VERBS[verb]))
        time.sleep(.25)
        x, y = (ITEMS if panel == "relay" else PANELS)[panel][2]
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(predicate, label):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            area = region()
            if predicate(area):
                return area
            time.sleep(.04)
        area.save(output / (label + "-missing.png"))
        raise AssertionError(label)

    def notice(verb, label):
        before = region()
        act(verb)

        def changed(image):
            return sum(ImageChops.difference(image, before).convert("L").histogram()[35:])

        shown = await_frame(lambda area: changed(area) >= 120, label)
        shown.save(output / f"{label}.png")
        await_frame(lambda area: changed(area) < 20, label + "-clear")
        return shown

    time.sleep(2)
    reference = notice("LookAt", "twelve-updates-literal")
    act("Open")
    time.sleep(1.0)
    act("Pull")
    time.sleep(1.5)
    actual = notice("Close", "measured-twelve-updates")
    assert ImageChops.difference(reference, actual).getbbox() is None, "The scheduler-count delta differed"

    act("Push", "relay")
    time.sleep(.28)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    time.sleep(.3)
    skipped = notice("LookAt", "escape-committed")
    assert ImageChops.difference(skipped, reference).getbbox() is not None, "Escape did not commit the end state"

    act("Open")
    time.sleep(1.0)
    act("Pull")
    time.sleep(1.5)
    actual = notice("Close", "measured-twelve-updates-after-escape")
    assert ImageChops.difference(reference, actual).getbbox() is None, "A new wait after Escape differed"
    return {"actual_matches_twelve_update_difference": True, "escape_committed": True,
            "new_wait_after_escape": True}
