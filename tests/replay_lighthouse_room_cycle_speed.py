"""Measure freeze and resume on fixed water pixels in the exact Studio export."""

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
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import parse_document


WATER = ((372, 454), (416, 454), (534, 454))
SKY = (492, 324)
DOOR_BORDER = (672, 384)


def measure(output, game, ramp, *, escape):
    label = "escape" if escape else "normal"
    with (output / f"room-cycle-speed-{label}.log").open("w") as log:
        proc = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--config={output.resolve() / (label + '.ini')}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
        )
        try:
            def capture():
                if proc.poll() is not None:
                    raise RuntimeError(f"Stock ScummVM exited in the {label} replay.")
                return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

            limit = time.monotonic() + 55
            while time.monotonic() < limit:
                frame = capture()
                if close_rgb(frame.getpixel(DOOR_BORDER), (60, 220, 90), 7):
                    break
                time.sleep(0.13)
            else:
                raise RuntimeError("The live Harbor door was not visible.")
            sky = frame.getpixel(SKY)
            if not close_rgb(sky, (70, 130, 190), 6):
                raise AssertionError(f"Harbor sky probe is not on its unchanged background: {sky}.")

            def sample():
                current = capture()
                if current.getpixel(SKY) != sky:
                    raise AssertionError("The fixed sky changed during the cycle interaction.")
                values = []
                for p in WATER:
                    pixel = current.getpixel(p)
                    found = [i for i, rgb in enumerate(ramp) if close_rgb(pixel, rgb, 6)]
                    if len(found) != 1:
                        raise AssertionError(f"Water probe {p} did not match exactly one ramp color: {pixel}.")
                    values.append(found[0])
                return tuple(values)

            initial = [sample()]
            for i in range(13):
                time.sleep(0.085 + (i % 5) * 0.013)
                initial.append(sample())
            if min(len(set(colors)) for colors in zip(*initial)) < 3:
                raise AssertionError(f"No original rotating water: {initial}.")

            _click(399, 552)
            time.sleep(0.24)
            _click(688, 400)  # real Pull on the existing Harbor Door
            subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

            start = time.monotonic()
            last = None
            stable_since = start
            frozen_at = None
            sent_escape = None
            after = []
            for i in range(110):
                now = time.monotonic()
                value = sample()
                if frozen_at is None:
                    if value != last:
                        last, stable_since = value, now
                    elif now - stable_since >= (0.50 if escape else 1.45):
                        frozen_at = now
                        capture().save(output / f"room-cycle-speed-{label}-frozen.png")
                        if escape:
                            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
                            sent_escape = time.monotonic()
                elif value != last or after:
                    after.append(value)
                    if min(len(colors) for colors in map(set, zip(*after))) >= 3:
                        if escape and now - sent_escape > 1.5:
                            raise AssertionError("Escape did not resume the motion promptly.")
                        capture().save(output / f"room-cycle-speed-{label}-resumed.png")
                        return {"motion": len(set(after)), "freeze_seconds": round(frozen_at - stable_since, 3),
                                "resume_seconds_after_pull": round(now - start, 3),
                                "resume_seconds_after_escape": round(now - sent_escape, 3) if escape else None}
                time.sleep(0.075 + (i % 7) * 0.009)
            raise AssertionError(f"Missing visible {label} freeze/resume: {last}, {frozen_at}, {after}.")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)


def run(output):
    browser = json.loads((output / "browser-room-cycle-speed.json").read_text())
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(output / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {f.name: sha256(f.read_bytes()).hexdigest() for f in (game / "tentacle.000", game / "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked game is required.")
    project = parse_document((game / "project.json").read_text())
    harbor = next(r for r in project.rooms if r.name == "Harbor")
    water = next(c for c in harbor.palette_cycles if c.name == "Wasser")
    ramp = tuple(harbor.palette[water.first:water.last+1])
    normal = measure(output, game, ramp, escape=False)
    escaped = measure(output, game, ramp, escape=True)
    if normal["resume_seconds_after_pull"] - escaped["resume_seconds_after_pull"] < 1:
        raise AssertionError("Escape did not skip the full authored pause.")
    outcome = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                              bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    endings = [outcome.get("uninterrupted_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    if not outcome["passed"] or endings != [0, 0]:
        raise AssertionError(f"The original endings did not both pass: {endings}.")
    (output / "native-room-cycle-speed.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, "normal": normal, "escape": escaped,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
