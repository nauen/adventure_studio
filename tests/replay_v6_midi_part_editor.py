"""Stock ScummVM replay of the exact normal Studio browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from check_v6_named_native_inspection import extract
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, ROOF
from station_named_music_pcm import measure_window

RATE = 44100
FREQ = tuple(440 * 2 ** ((note - 69) / 12) for note in (65, 79))
STATES = (
    ("Open", OPEN, "both", "42afea", None),
    ("Close", CLOSE, "part_zero_quiet", "2ec99e", ("imPlayerSetPartVolume", 50)),
    ("LookAt", (310, 534), "part_zero_off", "f0d23d", ("imPlayerSetOnOff", 0)),
    ("Push", (410, 534), "part_zero_restored", "9d64ba", ("imPlayerSetOnOff", 1)),
)

def observe(output, process):
    pcm = output / "station-alarm.raw"
    readings = {}
    for _, point, label, rgb, _ in STATES:
        _click(*point)
        _click(*PANELS["status"][2])
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            assert process.poll() is None
            screenshot = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(screenshot.getpixel(ROOF), bytes.fromhex(rgb), 8):
                screenshot.save(output / (label + ".png"))
                break
            time.sleep(.045)
        else:
            raise AssertionError(f"Native action did not reach {label}")
        time.sleep(.25)
        start = pcm.stat().st_size // 4 * 4
        time.sleep(1.05)
        end = pcm.stat().st_size // 4 * 4
        samples = pcm.read_bytes()[start:end]
        readings[label] = measure_window(samples, 0, len(samples)/(RATE*4), frequencies=FREQ)
        (output / "midi-part-readings.json").write_text(json.dumps(readings, indent=2) + "\n")

    baseline, quiet, off, restored = (readings[row[2]] for row in STATES)
    assert min(baseline) > 200, baseline
    assert .025 < quiet[0]/baseline[0] < .65, readings
    assert off[0] < .04 * baseline[0] and restored[0] > .50 * baseline[0], readings
    assert all(.45 < stage[1]/baseline[1] < 1.65 for stage in (quiet, off, restored)), readings
    return readings

if __name__ == "__main__":
    downloads, output = map(Path, sys.argv[1:])
    archive = downloads / "mobile.zip"
    assert archive.read_bytes() == (downloads / "desktop.zip").read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    game = extract(archive, output / "linked")
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    def unchanged():
        return hashes == {name: sha256((game / name).read_bytes()).hexdigest() for name in hashes}
    heard = run(game, output/"probe", game/"project.json", service_check_only=True,
                engine_debug=True, raw_pcm=True, service_observer=observe)
    assert heard["service_check_passed"] and unchanged()
    endings = run(game, output/"endings", game/"project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"] and unchanged()
    (output / "midi-part-editor-proof.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "native_sha256": hashes,
        "readings": heard["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")
