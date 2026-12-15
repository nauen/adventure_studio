"""Stock ScummVM replay of the exact normal Studio browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from check_v6_named_native_inspection import extract
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF
from check_station_midi_prepared_audio import _energy, read_stereo_s16le

RATE = 44100
FREQ = (440.0, 440.0 * 2 ** (5 / 12))
STATES = (
    ("Open", OPEN, "normal", "42afea", None),
    ("Close", CLOSE, "faster", "2ec99e", ("imPlayerSetSpeed", 192)),
    ("LookAt", (310, 534), "higher", "f0d23d", ("imPlayerSetTranspose", 0, 5)),
    ("Push", (410, 534), "held", "9d64ba", ("imPlayerSetSpeed", 0)),
    ("Pull", PULL, "continued", "50697d", ("imPlayerSetSpeed", 128)),
)


def analyze(raw, frequency):
    signal = read_stereo_s16le(raw, RATE)[0]
    width, hop = int(.055 * RATE), int(.02 * RATE)
    blocks = [signal[pos:pos + width] for pos in range(0, len(signal)-width, hop)]
    levels = [2 * max(_energy(block, RATE, frequency + df) for df in (-4, 0, 4)) ** .5 / width
              for block in blocks]
    pulse_width = int(.02 * RATE)
    rms = [(sum(sample * sample for sample in signal[pos:pos+pulse_width])/pulse_width)**.5
           for pos in range(0, len(signal)-pulse_width, pulse_width)]
    threshold = max(120, max(rms) * .23)
    edges = [i*.02 for i, current in enumerate(rms[1:], 1)
             if current >= threshold and current > 2.4 * max(100, rms[i-1])]
    intervals = [b-a for a,b in zip(edges, edges[1:]) if b-a > .16]
    return {"peak": max(levels), "onsets": len(edges),
            "period": median(intervals) if intervals else None}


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
        time.sleep(.3)
        start = pcm.stat().st_size // 4 * 4
        time.sleep(3.35)
        end = pcm.stat().st_size // 4 * 4
        samples = pcm.read_bytes()[start:end]
        (output / (label + ".pcm")).write_bytes(samples)
        readings[label] = [analyze(samples, frequency) for frequency in FREQ]
        (output / "midi-tempo-key-readings.json").write_text(json.dumps(readings, indent=2) + "\n")

    normal, faster, higher, held, continued = (readings[row[2]] for row in STATES)
    for seen, previous, period in ((normal[0], normal[1], .5), (faster[0], faster[1], 1/3),
                                   (higher[1], higher[0], 1/3), (continued[1], continued[0], .5)):
        assert seen["peak"] > max(160, previous["peak"] * 2.5), readings
        assert seen["onsets"] >= 4 and abs(seen["period"]-period) < .085, readings
    # Native speed zero freezes the event clock; an active note may be held.
    assert max(value["onsets"] for value in held) <= 1, readings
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
    (output / "midi-tempo-key-editor-proof.json").write_text(json.dumps({
        "passed": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "native_sha256": hashes,
        "readings": heard["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")
