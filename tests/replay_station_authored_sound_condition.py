"""Verify the exact normal Studio export in unmodified stock ScummVM."""

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from struct import iter_unpack
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import (
    HATCH_CLICK, WINDOW_CLICK, _click, run as play_station, window_color_observation,
    window_indicators_visible,
)


def cue_signal(pcm):
    """Project the stock SDL disk sink onto the original fixture's ~880 Hz tone."""
    if not pcm.is_file():
        return 0.0
    size=pcm.stat().st_size
    size-=size%4
    if size<24000:
        return 0.0
    with pcm.open("rb") as source:
        source.seek(size-24000)
        data=source.read(24000)
    samples=[pair[0] for pair in iter_unpack("<hh",data)][::4]
    energy=sum(x*x for x in samples)
    if not samples or energy<2000*len(samples):
        return 0.0
    best=0.0
    for rate in (44100,48000,22050):
        for frequency in range(862,911,4):
            w=frequency*2*math.pi*4/rate
            a=sum(x*math.sin(w*i) for i,x in enumerate(samples))
            b=sum(x*math.cos(w*i) for i,x in enumerate(samples))
            best=max(best,(a*a+b*b)*2/(len(samples)*energy))
    return best


def observe(output,process):
    pcm=output/"station-alarm.raw"
    log=[]
    def screenshot():
        if process.poll() is not None:
            raise RuntimeError("The stock game exited during the condition probe.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def pull(target):
        _click(399,552)
        time.sleep(.25)
        _click(*target)
        subprocess.run(["xdotool","mousemove","813","232"],check=True,timeout=5)
    def frame_as(phase,label):
        until=time.monotonic()+7
        while time.monotonic()<until:
            image=screenshot()
            counts,parts=window_color_observation(image)
            if window_indicators_visible(counts,phase,False,parts):
                image.save(output/f"live-predicate-{label}.png")
                log.append((label,counts))
                return
            time.sleep(.10)
        screenshot().save(output/f"live-predicate-{label}-last.png")
        raise AssertionError(f"Native condition did not show {phase} in {label}.")
    try:
        # The stock probe brings Ego to the idle original Airlock checkpoint.
        pull(HATCH_CLICK)
        time.sleep(.7)
        frame_as("idle","before")
        pull(WINDOW_CLICK)
        until=time.monotonic()+8
        peak=0.0
        while time.monotonic()<until:
            peak=cue_signal(pcm)
            if peak>.34:
                break
            time.sleep(.06)
        assert peak>.34, "The original VOC tone did not become audible."
        pull(HATCH_CLICK)
        frame_as("active","during")
        until=time.monotonic()+9
        quiet=None
        while time.monotonic()<until:
            if cue_signal(pcm)<.08:
                quiet=quiet or time.monotonic()
                if time.monotonic()-quiet>.36:
                    break
            else:
                quiet=None
            time.sleep(.07)
        else:
            raise AssertionError("The test awaited the real end of the audio but did not observe it.")
        pull(HATCH_CLICK)
        frame_as("idle","after")
        return {"stock_v6_native_sound_condition":True,"tone_projection":peak,"observations":log}
    finally:
        (output/"live-predicate-observations.json").write_text(json.dumps(log,indent=2)+"\n")


def run(evidence):
    browser = json.loads((evidence / "browser-native-sound-condition.json").read_text())
    saved = evidence / "station-native-sound-condition.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {n: sha256((game / n).read_bytes()).hexdigest() for n in ("tentacle.000", "tentacle.001")}
    assert hashes == browser["linked_sha256"]
    result = play_station(game, evidence / "gameplay", game / "project.json", airlock_pacing_observer=observe)
    codes = [result.get("normal_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and codes == [0, 0], f"Original Station endings changed: {codes}"
    (evidence / "native-sound-condition.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        **result["airlock_pacing_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))

