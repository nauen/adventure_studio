"""Play the exact linked Lighthouse project with independently authored indexed art."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb


def run(evidence):
    browser = json.loads((evidence / "browser-indexed-background.json").read_text())
    linked = evidence / "game"
    linked.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (linked / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((linked / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked game is required.")
    x, y = browser["marker_world"]
    marker = (192 + 2*x, 184 + 2*y)
    sky = (492, 324)
    with (evidence / "indexed-room-preview.log").open("w") as log:
        proc = subprocess.Popen(
            ["scummvm", f"--path={linked.resolve()}", f"--config={evidence.resolve() / 'marker.ini'}",
             "tentacle"], stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        )
        try:
            deadline = time.monotonic() + 55
            while time.monotonic() < deadline and proc.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                actual = frame.getpixel(marker)
                if (close_rgb(frame.getpixel(sky), tuple(browser["sky_rgb"]), 5) and
                        close_rgb(actual, tuple(browser["marker_rgb"]), 5) and
                        not close_rgb(actual, tuple(browser["baseline_marker_rgb"]), 10)):
                    frame.save(evidence / "indexed-room-preview.png")
                    break
                time.sleep(0.20)
            else:
                raise RuntimeError("The new marker and unchanged sky never appeared together.")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)
    result = play_lighthouse(linked, evidence / "gameplay", reward_rgb=(255, 220, 75),
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    exits = [result.get("uninterrupted_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    if not result["passed"] or exits != [0, 0]:
        raise RuntimeError(f"Original endings were not both reached: {exits}.")
    (evidence / "native-indexed-background.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "observed_pixel": actual,
        "native_palette_slots": browser["native_palette_slots"], "ending_exit_codes": exits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
