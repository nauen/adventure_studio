"""Research proof of native isSoundRunning on the exact existing Station game."""

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from struct import iter_unpack

from PIL import ImageGrab

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import canonical_json, export_document
from adventure_studio.scumm_station_probe import (
    HATCH_CLICK, WINDOW_CLICK, _click, run as play_station, window_color_observation,
    window_indicators_visible,
)
from adventure_studio.scumm_toolchain import compile_story_game
from station_live_predicate_fixture import SOUND, START, CHECK, station_live_predicate_fixture
from station_live_predicate_source_fixture import _pull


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


def run(upstream,evidence):
    source_dir=evidence/"source"
    studio=author_project(EXAMPLE.read_text(),source_dir)
    story,doc,active,quiet=station_live_predicate_fixture(studio)
    (source_dir/"station.studio.json").write_text(studio)
    build=evidence/"build"
    resources=build/"resources"
    resources.mkdir(parents=True)
    (build/"project.json").write_text(canonical_json(doc))
    export_document(doc,resources)
    input_source=resources/"Airlock.scc"
    original=input_source.read_text()
    edited,start=_pull(original,START[1],f"            startSound({SOUND});\n")
    edited,check=_pull(edited,CHECK[1],
                       f"            if ({active}) setObjectState({START[1]},2);\n"
                       f"            if ({quiet}) setObjectState({START[1]},1);\n")
    assert edited.replace(start,"",1).replace(check,"",1)==original
    input_source.write_text(edited)
    (source_dir/"Airlock-trial.scc").write_text(edited)
    compiler=evidence/"compiler"
    shutil.copytree(upstream,compiler)
    game=compile_story_game(build,compiler,evidence/"game")
    shutil.rmtree(compiler)
    result=play_station(game,evidence/"gameplay",build/"project.json",airlock_pacing_observer=observe)
    codes=[result.get("normal_native_ending_exit_code"),result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and codes==[0,0], f"Original Station endings changed: {codes}"
    (evidence/"source-live-sound-predicate.json").write_text(json.dumps({
        "passed":True,"scope":"source-only upstream trial in existing Station; no Studio authoring claim",
        "linked_sha256":{n:sha256((game/n).read_bytes()).hexdigest() for n in ("tentacle.000","tentacle.001")},
        "observed":result["airlock_pacing_observation"],"ending_exit_codes":codes,
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
