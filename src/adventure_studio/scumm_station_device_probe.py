"""Station 7: verify which alternative is heard from the exact authored SOUN."""
from array import array
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from .scumm_device_sound_probe import classify_device_tone, make_device_sound_probe_variants
from .scumm_dialogue_probe import _click
from .scumm_launch import close_rgb
from .scumm_native_soun import unpack_native_soun
from .scumm_project import SoundEffectStep, parse_document
from .scumm_station_probe import run as play_station


SOUND = "ConsoleSignal"
ROOM = "Control"
TARGET = "Door"
VERB = "Push"
RATE = 44100
_DOOR_CLICK = (768, 400)
_PUSH_VERB = (392, 524)


def _tones_between(path, start, end):
    size = ((int(end) - int(start)) // 4) * 4
    if size < 4:
        return set()
    with path.open("rb") as stream:
        stream.seek(start)
        raw = stream.read(size)
    pcm = array("h")
    pcm.frombytes(raw[:len(raw) // 4 * 4])
    if sys.byteorder != "little":
        pcm.byteswap()
    left = pcm[::2]
    width = RATE // 3
    if sys.byteorder != "little":
        left.byteswap()
    result = set()
    for offset in range(0, len(left) - width + 1, width // 2):
        tone = classify_device_tone(left[offset:offset + width].tobytes(), RATE)
        if tone:
            result.add(tone)
    return result


def _profile(game, output, driver, expected):
    work = output / driver
    work.mkdir(parents=True, exist_ok=True)
    stream = work / "audio.raw"
    config = ["scummvm", f"--path={game.resolve()}", f"--savepath={work.resolve()}",
              f"--config={work.resolve() / 'scummvm.ini'}", f"--music-driver={driver}",
              "--music-volume=255", f"--output-rate={RATE}"]
    if driver == "fluidsynth":
        font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))), None)
        if font is None:
            raise RuntimeError("The General MIDI comparison needs the system SoundFont.")
        config.append(f"--soundfont={font}")
    config.append("tentacle")
    with (work / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(config, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                     "SDL_DISKAUDIOFILE": str(stream.resolve())})
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline and proc.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if frame.size == (1024, 768) and close_rgb(frame.getpixel((208, 224)), (65, 88, 120), 8):
                    frame.save(work / "control-before.png")
                    break
                time.sleep(0.25)
            else:
                raise RuntimeError(f"{driver}: the existing Station Control room did not appear.")
            baseline_a = stream.stat().st_size if stream.exists() else 0
            time.sleep(0.7)
            baseline_b = stream.stat().st_size if stream.exists() else 0
            if _tones_between(stream, baseline_a, baseline_b):
                raise RuntimeError(f"{driver}: a device-test tone was already present before interaction.")
            _click(*_PUSH_VERB)
            time.sleep(0.25)
            _click(*_DOOR_CLICK)
            after = time.monotonic() + 10
            observed = set()
            while time.monotonic() < after and proc.poll() is None:
                if stream.exists():
                    observed |= _tones_between(stream, baseline_b, stream.stat().st_size)
                if observed:
                    break
                time.sleep(0.22)
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            frame.save(work / "control-after.png")
            if observed != {expected}:
                raise RuntimeError(f"{driver}: expected {expected}, heard {sorted(observed)}.")
            if not close_rgb(frame.getpixel((208, 224)), (65, 88, 120), 8):
                raise RuntimeError(f"{driver}: the authoring test changed the ordinary Control route.")
            return {"driver": driver, "heard": expected, "native_rate": RATE}
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)


def run(evidence: Path):
    browser = json.loads((evidence / "browser-device-sound.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(data).hexdigest()
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("Both devices must play the exact browser-linked resources.")
    doc = parse_document((game / "project.json").read_text())
    sound, = [a for a in doc.device_sound_assets if a.id == SOUND and a.room == ROOM]
    assert unpack_native_soun(sound.soun) == make_device_sound_probe_variants()
    native = bytes(value ^ 0x69 for value in (game / "tentacle.001").read_bytes())
    assert sound.soun in native, "ScummC did not link the exact authored multi-device SOUN"
    cue, = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, VERB)]
    assert cue.steps == (SoundEffectStep(SOUND, "start"),)

    profiles = [_profile(game, evidence / "profiles", "fluidsynth", "gmd"),
                _profile(game, evidence / "profiles", "adlib", "adl")]
    regression = play_station(game, evidence / "gameplay", game / "project.json")
    if not regression["passed"]:
        raise RuntimeError("The existing Station 7 playthroughs no longer pass.")
    exits = [regression.get("normal_native_ending_exit_code"),
             regression.get("loaded_native_ending_exit_code")]
    if exits != [0, 0]:
        raise RuntimeError(f"Original Station endings were not both reached: {exits}.")
    result = {"passed": True, "linked_sha256": hashes, "profiles": profiles, "ending_exit_codes": exits}
    (evidence / "native-device-sound.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
