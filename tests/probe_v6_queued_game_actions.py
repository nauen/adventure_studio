"""Observe waiting for the active sentence and cancelling a later sentence."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab


def run(compiler, charset, output):
    output.mkdir(parents=True, exist_ok=True)
    colors = ((0, 0, 0), (20, 90, 120), (222, 70, 80), (53, 217, 103), (47, 150, 230))
    palette = [v for color in colors for v in color] + [0] * (768 - 3 * len(colors))
    for label, dimensions in (("Room", (320, 200)), ("Art", (16, 16))):
        picture = Image.new("P", dimensions, 1)
        picture.putpalette(palette)
        picture.save(output / (label + ".bmp"))
    (output / "Fixture.char").write_bytes(charset.read_bytes())
    source = Path(__file__).with_name("fixtures") / "v6_queued_game_actions.scc"
    (output / "Queue.scc").write_bytes(source.read_bytes())
    subprocess.run([compiler / "scc", "-V", "6", "-I", charset.parents[2] / "include", "-R", output,
                    "-o", "Queue.roobj", "Queue.scc"], cwd=output, check=True)
    subprocess.run([compiler / "sld", "-o", output / "tentacle", "-key", "0x69", "Queue.roobj"],
                   cwd=output, check=True)

    def verify_view(image, slots):
        return all(max(abs(a-b) for a,b in zip(image.getpixel((192 + 2*x, 184 + 104)), colors[slot])) <= 10
                   for x, slot in zip((64, 124, 184), slots))

    with (output / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={output}", f"--savepath={output}",
             f"--config={output / 'scummvm.ini'}", "--music-driver=null", "tentacle"],
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"}, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for label, witness in (("first-finished", (2,1,1)), ("second-pending", (2,3,1)),
                                   ("cancelled-and-independent-finished", (2,3,4))):
                end = time.monotonic() + 16
                while time.monotonic() < end and player.poll() is None:
                    view = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                    if verify_view(view, witness):
                        view.save(output / f"{label}.png")
                        break
                    time.sleep(.06)
                else:
                    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"{label}-missing.png")
                    raise AssertionError(f"Native queued action not observed: {label}")
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)
    (output / "queued-actions.json").write_text(json.dumps({
        "passed": True, "wait_returned_after_first_completed": True,
        "second_action_started_then_was_cancelled": True, "independent_routine_completed": True,
        "linked_sha256": {file.name: sha256(file.read_bytes()).hexdigest()
                          for file in output.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(value).resolve() for value in sys.argv[1:]))
