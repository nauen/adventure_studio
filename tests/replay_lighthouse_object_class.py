"""Observe the native class response and the real clickability independently."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_lighthouse
from adventure_studio.scumm_station_probe import _measure
from lighthouse_movable_lamp_observer import count_sprite_pixels, OLD, NEW

LIGHT, BACK, LAMP = (656,400), (448,400), (528,328)
OPEN, PUSH, PULL, CLOSE = (237,534), (414,534), (414,562), (240,562)
REGION = (462,275,565,282)
COLORS = {"locked":(250,48,96), "unlocked":(48,250,240), "neutral":(86,88,98)}


def observe(output, process):
    samples = []

    def require(label, position, color, stable=0.0):
        deadline = time.monotonic() + 8
        matching_since = None
        while time.monotonic() < deadline:
            assert process.poll() is None
            im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            sprite = {k: count_sprite_pixels(im, location) for k,location in (("old",OLD),("new",NEW))}
            markers = {name: _measure(im, REGION,rgb)[0] for name,rgb in COLORS.items()}
            if (sprite[position] >= 600 and all(v < 12 for k,v in sprite.items() if k != position)
                    and markers[color] >= 50 and all(v < 10 for k,v in markers.items() if k != color)):
                now = time.monotonic()
                matching_since = now if matching_since is None else matching_since
                if now - matching_since >= stable:
                    im.save(output / f"native-object-class-{label}.png")
                    samples.append({"label":label,"sprite":sprite,"marker":markers})
                    return
            else:
                matching_since = None
            time.sleep(.06)
        im.save(output / f"native-object-class-{label}-last.png")
        raise AssertionError(f"{label}: expected {position} and {color}; actual {sprite} and {markers}")

    def activate(verb, point):
        _click(*verb)
        time.sleep(.3)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def verify_works(stage):
        activate(OPEN, LIGHT)
        require(f"{stage}-move", "new", "unlocked")
        activate(OPEN, (192+2*NEW[0]+16,184+2*NEW[1]+16))
        require(f"{stage}-restored", "old", "unlocked")

    require("baseline", "old", "neutral")
    activate(PUSH, BACK)
    require("initial-class", "old", "unlocked")
    verify_works("initial")
    activate(PULL, LAMP)
    require("lock-action", "old", "neutral")
    activate(PUSH, BACK)
    require("locked-class", "old", "locked")
    activate(OPEN, LIGHT)
    require("locked-click-no-movement", "old", "locked", stable=1.5)
    activate(CLOSE, LAMP)
    require("unlock-action", "old", "neutral")
    activate(PUSH, BACK)
    require("unlocked-class", "old", "unlocked")
    verify_works("unlocked")
    return samples


def run(evidence):
    browser = json.loads((evidence / "browser-object-class.json").read_text())
    saved = evidence / "lighthouse-object-class.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    native = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45),
                             bound_actor_region=(192, 184, 832, 472),
                             lantern_observer=observe)
    codes = [native.get("uninterrupted_native_ending_exit_code"),
             native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes == [0, 0]
    (evidence / "native-object-class.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "observations": native["lantern_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
