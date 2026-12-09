"""Native witness: Harbor camera limits must not restrict player motion."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _walk_click
from lighthouse_camera_bounds_oracle import bounded_target, harbor_composition
from replay_lighthouse_camera_cut import run


def observe(viewport, output, process, door):
    BOOT, LEFT, RIGHT, SHOT = 160, 224, 384, 320

    def detect():
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, predicate, *, settle=.12, timeout=9, frame_matches=None):
        deadline = time.monotonic() + timeout
        steady, previous, trace = None, None, []
        while time.monotonic() < deadline and process.poll() is None:
            frame = detect()
            observation = harbor_composition(viewport, frame)
            now = time.monotonic()
            if observation != previous:
                trace.append(observation)
                previous = observation
            if (observation is not None and predicate(*observation)
                    and (frame_matches is None or frame_matches(frame))):
                steady = now if steady is None else steady
                if now - steady >= settle:
                    frame.save(output / ("camera-bounds-" + label + ".png"))
                    return observation
            else:
                steady = None
            time.sleep(.025)
        detect().save(output / ("camera-bounds-" + label + "-missing.png"))
        raise AssertionError((label, trace[-25:]))

    def input_cursor(frame):
        # The parked stock cursor is a pale cross on the Harbor sky. A
        # restored cursor is independent of whether follow re-centers yet.
        ink = (213, 210, 197)
        return all(frame.getpixel(point) == ink for point in
                   ((801, 232), (824, 232), (815, 224), (815, 240)))

    def park_cursor():
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def sentence(frame):
        return frame.crop((330, 475, 695, 496)).tobytes()

    def action(verb, label):
        park_cursor()
        camera, _ = wait(label + "-before-input", lambda c, e: True,
                         frame_matches=input_cursor)
        idle_sentence = sentence(detect())
        _click(414, 562 if verb == "Pull" else 534)
        time.sleep(.25)
        # Reproject the known initial door hotspot using measured camera
        # motion, not the action's requested center. Allow the game to
        # sample the object under the cursor before submitting the verb.
        subprocess.run(["xdotool", "mousemove", str(door[0] - 2 * (camera - BOOT)),
                        str(door[1]), "sleep", "0.15", "click", "1"],
                       check=True, timeout=5)
        park_cursor()
        if verb == "Push":
            # The stock sentence stays queued during Ego's approach. A
            # fresh Walk To here would cancel Push before it took effect.
            wait(label + "-queued", lambda c, e: True, settle=0,
                 frame_matches=lambda frame: sentence(frame) != idle_sentence)
            wait(label + "-completed", lambda c, e: True,
                 frame_matches=lambda frame: sentence(frame) == idle_sentence)

    def walk(label, target, final_predicate):
        for waypoint_index in range(3):
            camera, _ = wait(f"{label}-view-{waypoint_index}", lambda c, e: True)
            waypoint, screen = bounded_target(camera, target)
            _walk_click(screen, 452)
            hit = wait(f"{label}-move-{waypoint_index}",
                       lambda c, e: e is not None and abs(e - waypoint) <= 14,
                       settle=.24)
            if waypoint == target:
                return wait(label + "-settled", lambda c, e: (
                    e is not None and abs(e - target) <= 14 and final_predicate(c)
                ), settle=.30)
        raise AssertionError((label, target, hit))

    wait("baseline", lambda c, e: c == BOOT)
    traces = {}
    for branch in ("normal", "escape"):
        action("Pull", branch)
        wait(branch + "-cut-before-bounds", lambda c, e: c == SHOT, settle=0,
             frame_matches=lambda frame: not input_cursor(frame))
        hold_start = time.monotonic()
        if branch == "escape":
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
        wait(branch + "-input-restored", lambda c, e: True,
             timeout=2 if branch == "escape" else 6, frame_matches=input_cursor)
        hold_elapsed = time.monotonic() - hold_start
        if branch == "escape":
            assert hold_elapsed < 2.5, hold_elapsed  # returned before the authored three seconds
        # Force the normal follow threshold on the right, not just a
        # position within its dead zone. Both destinations are still walkable.
        restricted_right = walk(branch + "-bounded-right", 520, lambda c: c == RIGHT)
        restricted_left = walk(branch + "-bounded-left", 128, lambda c: c == LEFT)
        action("Push", branch + "-release")
        free_right = walk(branch + "-free-right", 560, lambda c: c > RIGHT)
        free_left = walk(branch + "-free-left", 128, lambda c: c == BOOT)
        traces[branch] = {
            "input_restored_seconds": round(hold_elapsed, 3),
            "bounded_right": restricted_right, "bounded_left": restricted_left,
            "free_right": free_right, "free_left": free_left,
        }
    return traces


if __name__ == "__main__":
    evidence = Path(sys.argv[1])
    browser = json.loads((evidence / "browser-camera-bounds.json").read_text())
    assert browser["reopen_width"] == 430
    assert sha256((evidence / "adventure.zip").read_bytes()).hexdigest() == browser["archive_sha256"]
    run(evidence, observer=observe, proof="camera-bounds")
