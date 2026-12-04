"""Read the actual compiled Harbor Note pixels and complete the Lighthouse game."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageGrab

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_object_background_key import compose_object_indices


def run(evidence):
    browser = json.loads((evidence / "browser-object-key.json").read_text())
    output = evidence / "game"
    output.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "story.json", "project.json"):
            (output / name).write_bytes(bundle.read(name))
    hashes = {name:sha256((output / name).read_bytes()).hexdigest() for name in names}
    assert browser["passed"] and hashes == browser["linked_sha256"]
    exported = parse_document((output / "project.json").read_text())
    room = next(r for r in exported.rooms if r.name == browser["room"])
    note = next(h for h in room.hotspots if h.id == browser["object"])
    assert note.object_background_key == browser["key"] == 2
    indices = compose_object_indices(room, note, 1, note.object_background_key)
    expected = [room.palette[i] for i in indices]
    before = [room.palette[i] for i in note.sprite_pixels]
    assert sum(a != b for a,b in zip(expected,before)) == browser["changed"] == 196
    with Image.open(evidence / "expected-composite.png") as preview:
        assert preview.convert("RGB").tobytes() == bytes(c for color in expected for c in color)

    # Real target at camera 160. v6 draws Classic object strips at multiples
    # of 8 world pixels; the compiler samples the backdrop at authored X=125.
    x0 = 192 + 2 * (note.x // 8) * 8
    y0 = 184 + 2 * note.y
    with (evidence / "stock-object-key.log").open("w") as log:
        proc = subprocess.Popen(
            ["scummvm", f"--path={output.resolve()}", f"--config={evidence.resolve() / 'object-key.ini'}",
             "tentacle"], stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ,"SDL_AUDIODRIVER":"dummy"},
        )
        try:
            until = time.monotonic() + 55
            while time.monotonic() < until and proc.poll() is None:
                image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                actual = [image.getpixel((x0+2*x+1,y0+2*y+1))
                          for y in range(note.height) for x in range(note.width)]
                changed_matches = sum(close_rgb(c,a,6) and not close_rgb(c,b,12)
                                      for a,b,c in zip(expected,before,actual) if a != b)
                original_preserved = sum(close_rgb(c,a,6)
                                         for a,b,c in zip(expected,before,actual) if a == b)
                if (changed_matches,original_preserved) == (196,60):
                    image.save(evidence / "native-object-key-harbor.png")
                    break
                time.sleep(0.20)
            else:
                image.save(evidence / "native-object-key-timeout.png")
                raise AssertionError(f"Harbor note: keyed/preserved matches were {changed_matches}/{original_preserved}")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)
    result = play_lighthouse(output,evidence/"gameplay",reward_rgb=(255,220,75),
                            bound_actor_rgb=(195,40,45),bound_actor_region=(192,184,832,472))
    codes = [result.get("uninterrupted_native_ending_exit_code"),result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and codes == [0,0], codes
    (evidence / "native-object-key.json").write_text(json.dumps({
        "passed":True, "linked_sha256":hashes,"replaced_by_background":changed_matches,
        "unchanged_note_border":original_preserved,"ending_exit_codes":codes,
    },indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
