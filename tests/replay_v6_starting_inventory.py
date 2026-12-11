"""Verify the frozen browser export after native startup finishes, before input."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _walk_click
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_station_probe import observation

DIGEST = "d378972ea6114561c37472d23f5ad0f338de07a8594be94a48adb2c79929c27e"


def run(frozen, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(frozen) as old:
        mobile = old.read("starts-430.zip")
        assert mobile == old.read("starts-1440.zip")
        assert sha256(mobile).hexdigest() == DIGEST
        assert old.read("with-items-430.studio.json") == old.read("with-items-1440.studio.json")
        assert old.read("cleared-430.zip") == old.read("recorded-baseline.zip")
        (output / "starts-430.zip").write_bytes(mobile)
        (output / "starting-inventory-studio.json").write_bytes(old.read("starting-inventory-studio.json"))
    with ZipFile(output / "starts-430.zip") as authored:
        for name in ("tentacle.000", "tentacle.001"):
            (output / name).write_bytes(authored.read(name))

    with (output / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(["scummvm", f"--path={output.resolve()}",
                                 f"--config={output.resolve() / 'clean.ini'}",
                                 "--music-driver=null", "tentacle"], stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        def stable(label, rgb, origin):
            stop = time.monotonic() + 16
            witness = None
            stable_count = 0
            elapsed = None
            began = time.monotonic()
            while time.monotonic() < stop and proc.poll() is None:
                image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                assert image.size == (1024, 768), image.size
                image.save(output / f"scummvm-{label}.png")
                frame = observation(output, label)
                if close_rgb(frame["room_pixel"], rgb, 8):
                    if elapsed is None:
                        elapsed = time.monotonic() - began
                        image.save(output / f"scummvm-{label}-first-room-frame.png")
                    count = frame["inventory"]
                    try:
                        assert count["tool"] >= 40 and count["relay"] >= 40 and count["coolant"] < 10
                        assert frame["pickups"][origin] < 10
                        stable_count += 1
                        if stable_count == 4:
                            return {"inventory": count, "room_pickups": frame["pickups"],
                                    "stable_samples": stable_count, "seconds": time.monotonic() - began}
                    except AssertionError:
                        witness = frame
                        stable_count = 0
                time.sleep(.25)
            raise AssertionError((label, proc.poll(), witness))

        try:
            first = stable("control-before-input", (65, 88, 120), "tool")
            _walk_click(768, 400)
            second = stable("service-after-input", (80, 105, 125), "relay")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    (output / "starting-inventory-native.json").write_text(json.dumps({
        "passed": True, "browser_zip_sha256": DIGEST, "first_room_before_input": first,
        "after_room_change": second,
        "linked": {name: sha256((output / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
