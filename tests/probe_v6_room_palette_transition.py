"""Measure one native room-palette interpolation and its untouched neighbor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab

from adventure_studio.scumm_room_palette_sets import RoomPaletteSet, install_room_palette_sets

BASE, TARGET, NEIGHBOR, OTHER_TARGET = (229, 30, 60), (45, 210, 115), (43, 74, 219), (215, 54, 203)


def run(compiler, charset, output):
    output.mkdir(parents=True, exist_ok=True)
    colors = ((0, 0, 0), (0, 0, 0), BASE, NEIGHBOR)
    image = Image.new("P", (320, 200), 2)
    image.paste(3, (160, 0, 320, 200))
    image.putpalette([v for color in colors for v in color] + [0] * (768 - 3 * len(colors)))
    image.save(output / "Room.bmp")
    (output / "Fixture.char").write_bytes(charset.read_bytes())
    source = Path(__file__).with_name("fixtures") / "v6_room_palette_transition.scc"
    (output / "Transition.scc").write_bytes(source.read_bytes())
    subprocess.run([compiler / "scc", "-V", "6", "-I", charset.parents[2] / "include", "-R", output,
                    "-o", "Transition.roobj", "Transition.scc"], cwd=output, check=True)
    room = output / "Transition.roobj"
    room.write_bytes(install_room_palette_sets(room.read_bytes(), (
        RoomPaletteSet("Abend", ((2, TARGET), (3, OTHER_TARGET))),
    )))
    subprocess.run([compiler / "sld", "-o", output / "tentacle", "-key", "0x69", "Transition.roobj"],
                   cwd=output, check=True)

    def near(first, second):
        return max(abs(a - b) for a, b in zip(first, second)) <= 10

    def observe(label, predicate):
        end = time.monotonic() + 14
        while time.monotonic() < end and player.poll() is None:
            view = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            moving, neighbor = view.getpixel((352,304)), view.getpixel((672,304))
            if near(neighbor, NEIGHBOR) and predicate(moving):
                view.save(output / f"{label}.png")
                return moving
            time.sleep(.045)
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"{label}-missing.png")
        raise AssertionError(f"Native palette stage not observed: {label}")

    with (output / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={output}", f"--savepath={output}", f"--config={output / 'scummvm.ini'}",
             "--music-driver=null", "tentacle"], env={**os.environ, "SDL_AUDIODRIVER": "dummy"},
            stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            beginning = observe("before", lambda rgb: near(rgb, BASE))
            middle = observe("during", lambda rgb: 90 <= rgb[0] <= 170 and 65 <= rgb[1] <= 170)
            end = observe("after", lambda rgb: near(rgb, TARGET))
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)
    (output / "palette-transition.json").write_text(json.dumps({
        "passed": True, "before": beginning, "during": middle, "after": end, "neighbor_preserved": True,
        "linked_sha256": {file.name: sha256(file.read_bytes()).hexdigest()
                          for file in output.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(value).resolve() for value in sys.argv[1:]))
