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
from check_station_midi_prepared_audio import _energy, read_stereo_s16le

RATE = 44100
STATES = (
    (OPEN, "center", "42afea"),
    (CLOSE, "left", "2ec99e"),
    ((310, 534), "right", "f0d23d"),
    ((410, 534), "restored", "9d64ba"),
)


def analyze(raw):
    width, hop = int(.055 * RATE), int(.02 * RATE)
    levels = []
    for signal in read_stereo_s16le(raw, RATE):
        blocks = (signal[p:p + width] for p in range(0, len(signal)-width, hop))
        levels.append(max(2 * max(_energy(block, RATE, f) for f in (436, 440, 444)) ** .5 / width
                          for block in blocks))
    return levels


def observe(output, process):
    pcm = output / "station-alarm.raw"
    readings = {}
    for point, label, rgb in STATES:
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
        time.sleep(.3)
        start = pcm.stat().st_size // 4 * 4
        time.sleep(1.7)
        end = pcm.stat().st_size // 4 * 4
        samples = pcm.read_bytes()[start:end]
        (output / (label + ".pcm")).write_bytes(samples)
        readings[label] = analyze(samples)
        (output / "midi-pan-readings.json").write_text(json.dumps(readings, indent=2) + "\n")

    center, left, right, restored = (readings[label] for _, label, _ in STATES)
    for both in (center, restored):
        assert min(both) > 160 and max(both) < 1.65 * min(both), readings
    assert left[0] > max(160, 2 * left[1]), readings
    assert right[1] > max(160, 2 * right[0]), readings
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
    (output / "midi-pan-editor-proof.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "native_sha256": hashes,
        "readings": heard["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")
