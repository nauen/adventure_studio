"""Observe moving water at fixed pixels in the exact browser-linked Lighthouse."""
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
from adventure_studio.scumm_project import parse_document


def run(evidence):
    browser = json.loads((evidence / "browser-room-cycl.json").read_text())
    linked = evidence / "game"
    linked.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (linked / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((linked / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked game is required.")
    document = parse_document((linked / "project.json").read_text())
    room = next(room for room in document.rooms if room.name == browser["room"])
    applied, = [cycle for cycle in room.palette_cycles if cycle.name == "Wasser"]
    ramp = tuple(room.palette[applied.first:applied.last+1])
    fixed = ((372, 454), (416, 454), (534, 454))
    sky = (492, 324)
    expected_sky = tuple(browser["preview_before"]["sky"])
    output = evidence / "moving-water"
    output.mkdir(exist_ok=True)
    with (output / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(
            ["scummvm", f"--path={linked.resolve()}", f"--config={output.resolve() / 'colour.ini'}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        )
        try:
            limit = time.monotonic() + 55
            while time.monotonic() < limit and proc.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if close_rgb(frame.getpixel(sky), expected_sky, 5):
                    break
                time.sleep(0.18)
            else:
                raise RuntimeError("The Lighthouse room never became visible.")
            still_sky = frame.getpixel(sky)
            samples = []
            for index in range(26):
                if proc.poll() is not None:
                    raise RuntimeError("The stock runtime terminated before the water proof.")
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if index % 4 == 0:
                    frame.save(output / f"water-{index:02}.png")
                assert frame.getpixel(sky) == still_sky, "The sky changed."
                samples.append(tuple(frame.getpixel(p) for p in fixed))
                time.sleep(0.12 + (index % 5) * 0.045)
            def hits(coords):
                # The stock 16-bit presenter quantizes source colors. Require
                # each sample to identify just one authored ramp entry.
                return {i for value in coords for i, wanted in enumerate(ramp) if close_rgb(value, wanted, 6)}
            animated = [(len(hits(colors)) if all(len(hits([value])) == 1 for value in colors) else 0)
                        for colors in zip(*samples)]
            if max(animated) < 3:
                raise RuntimeError(f"No credible animation on fixed water pixels: {animated}")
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
    (evidence / "native-room-cycl.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "water_palette_entries_observed": animated,
        "water_rgb": [sorted(set(values)) for values in zip(*samples)],
        "sky_static": True, "sky_rgb": still_sky, "ending_exit_codes": exits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
