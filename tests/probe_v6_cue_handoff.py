"""Distinguish starting another routine from transferring the current v6 slot."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab


COLORS = ((0, 0, 0), (20, 90, 120), (222, 70, 80), (53, 217, 103),
          (47, 150, 230), (231, 148, 49), (240, 33, 225))
POINTS = ((64, 52), (64, 68), (124, 52), (124, 68), (184, 52), (184, 68))
BEFORE, STARTED, ENDED = (1,) * 6, (2, 5, 3, 1, 4, 1), (2, 5, 3, 1, 4, 4)


def run(compiler, charset, output):
    output.mkdir(parents=True, exist_ok=True)
    room = Image.new("P", (320, 200), 1)
    room.putpalette([v for rgb in COLORS for v in rgb] + [0] * (768 - 3 * len(COLORS)))
    room.save(output / "Room.bmp")
    (output / "Fixture.char").write_bytes(charset.read_bytes())
    source = Path(__file__).with_name("fixtures") / "v6_cue_handoff.scc"
    (output / "Handoff.scc").write_bytes(source.read_bytes())
    subprocess.run([compiler / "scc", "-V", "6", "-R", output, "-o", "Handoff.roobj", "Handoff.scc"],
                   cwd=output, check=True)
    subprocess.run([compiler / "sld", "-o", output / "tentacle", "-key", "0x69", "Handoff.roobj"],
                   cwd=output, check=True)

    def verify_view(image, slots):
        return all(max(abs(a-b) for a, b in zip(image.getpixel((192 + 2*x, 184 + 2*y)), COLORS[slot])) <= 10
                   for (x, y), slot in zip(POINTS, slots))

    with (output / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={output}", f"--savepath={output}",
             f"--config={output / 'scummvm.ini'}", "--music-driver=null", "tentacle"],
            env={**os.environ, "SDL_AUDIODRIVER": "dummy"}, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for label, witness in (("before", BEFORE), ("active", STARTED), ("independent-ended", ENDED)):
                end = time.monotonic() + 16
                while time.monotonic() < end and player.poll() is None:
                    view = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                    if verify_view(view, witness):
                        view.save(output / f"{label}.png")
                        break
                    time.sleep(.06)
                else:
                    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"{label}-missing.png")
                    raise AssertionError(f"Native handoff frame not observed: {label}")
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)
    (output / "cue-handoff.json").write_text(json.dumps({
        "passed": True, "ordinary_source_alive_at_destination": True,
        "ordinary_source_resumed": True, "native_source_ended_before_destination": True,
        "argument_preserved": 41, "independent_completed": True,
        "linked_sha256": {file.name: sha256(file.read_bytes()).hexdigest()
                          for file in output.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(value).resolve() for value in sys.argv[1:]))
