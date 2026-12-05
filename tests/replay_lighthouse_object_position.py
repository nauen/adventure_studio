"""Replay the exact browser-linked Lighthouse object-position branches."""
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
from lighthouse_movable_lamp_observer import count_sprite_pixels
from lighthouse_object_position_fixture import POSITIONS

LIGHT_SWITCH = (656,400)
BACK = (448,400)
CLOSE, OPEN = (240,562), (237,534)
REGION = (462,275,565,282)
COLORS = {"x-low":(250,48,96), "x-high":(48,250,240),
          "y-low":(255,192,96), "y-high":(192,96,250), "neutral":(86,88,98)}


def observe(output, process):
    samples = []

    def require(label, position, color):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            assert process.poll() is None
            im = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            sprite = {name: count_sprite_pixels(im, location) for name, location, _ in POSITIONS}
            markers = {name: _measure(im, REGION,rgb)[0] for name,rgb in COLORS.items()}
            if (sprite[position] >= 600 and all(v < 12 for k,v in sprite.items() if k != position)
                    and markers[color] >= 50 and all(v < 10 for k,v in markers.items() if k != color)):
                im.save(output / f"native-object-position-{label}.png")
                samples.append({"label":label,"sprite":sprite,"marker":markers})
                return
            time.sleep(.06)
        im.save(output / f"native-object-position-{label}-last.png")
        raise AssertionError(f"{label}: expected {position} and {color}; actual {sprite} and {markers}")

    def activate(verb, point):
        _click(*verb)
        time.sleep(.3)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    for label, _, move in POSITIONS:
        side = "low" if move is None else "high"
        if move is None:
            require("before", label, "neutral")
        else:
            activate(move, BACK)
            require(f"{label}-move", label, f"y-{'low' if label == 'boundary' else 'high'}")
        activate(CLOSE, LIGHT_SWITCH)
        require(f"{label}-x", label, f"x-{side}")
        activate(OPEN, BACK)
        require(f"{label}-y", label, f"y-{side}")
    px, py = POSITIONS[-1][1]
    activate(OPEN, (192+2*px+16,184+2*py+16))
    require("original-lamp-restored", "initial", "y-high")
    return samples


def run(evidence):
    browser = json.loads((evidence / "browser-object-position.json").read_text())
    saved = evidence / "lighthouse-object-position.studio.json"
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
    (evidence / "native-object-position.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "observations": native["lantern_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
