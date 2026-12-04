"""Read one Actor's actual room while the original player route changes room."""

import os
import subprocess
import time

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import (
    ACTORS, HATCH_CLICK, PANELS, WINDOW_CLICK, _click, _measure,
    window_color_observation, window_indicators_visible,
)

def pull(target):
    _click(399, 552)
    time.sleep(.28)
    _click(*target)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)


def await_measure(output, process, label, observe):
    until = time.monotonic() + 8
    while time.monotonic() < until:
        assert process.poll() is None
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        ok, counts = observe(image)
        if ok:
            image.save(output / f"native-actor-room-{label}.png")
            return counts
        time.sleep(.18)
    image.save(output / f"native-actor-room-{label}-last.png")
    raise AssertionError(f"{label}: the stock image did not reach the expected marker: {counts}")


def service(output, process, restore_target=None):
    active_rgb, region, center = PANELS["status"]
    def frame(active):
        def observe(image):
            count = _measure(image, region, active_rgb)[0]
            cover = _measure(image, region, (60, 220, 90))[0]
            # In Service the original checkpoint already proved the Actor is drawn.
            # Confirm the Robot still has its original costume color in the room.
            rgb, actor_region, _, _ = ACTORS["robot"]
            robot = _measure(image, actor_region, rgb)[0]
            return ((count >= 512 and cover < 10 if active else count < 10 and cover >= 40)
                    and robot >= 500, {"active": count, "cover": cover, "robot": robot})
        return observe
    before = await_measure(output, process, "service-idle", frame(False))
    pull(center)
    present = await_measure(output, process, "service-actor-present", frame(True))
    pull(restore_target or center)
    after = await_measure(output, process, "service-restored", frame(False))
    return {"before": before, "present": present, "restored": after}


def airlock(output, process, activate_target=WINDOW_CLICK, check_target=HATCH_CLICK):
    def frame(phase):
        def observe(image):
            counts, parts = window_color_observation(image)
            return window_indicators_visible(counts, phase, False, parts), counts
        return observe
    before = await_measure(output, process, "airlock-idle", frame("idle"))
    pull(activate_target)
    control = await_measure(output, process, "airlock-activated-control", frame("active"))
    pull(check_target)
    absent = await_measure(output, process, "airlock-actor-absent", frame("idle"))
    return {"before": before, "active_control": control, "absent": absent}
