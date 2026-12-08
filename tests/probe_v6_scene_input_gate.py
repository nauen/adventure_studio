"""Separate stock v6 cursor-state and world-input tests. Not authoring evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _measure, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


PANEL, ROOM = "StatusPanel", "Service"
AREA = (470, 244, 566, 298)
MARKERS = {
    "frozen": (48, 250, 240), "ready": (250, 180, 34),
    "acted": (102, 244, 89), "wrong": (250, 48, 96),
}


def color(name):
    return "setRoomColor("+",".join(map(str, MARKERS[name]))+",12);"


# The test touches only the documented v6 state surface. A native state
# failure must be visible, not inferred from mouse movement alone.
GATE = f"""

ASGameVar_InputProbeOk = 1;
cursorOn();
userPutOn();
cursorOff();
if (VAR_CURSORSTATE != 0 || VAR_USERPUT != 1) ASGameVar_InputProbeOk = 0;
softCursorOff();
if (VAR_CURSORSTATE != -1) ASGameVar_InputProbeOk = 0;
softCursorOn();
if (VAR_CURSORSTATE != 0) ASGameVar_InputProbeOk = 0;
cursorOn();
userPutOff();
if (VAR_CURSORSTATE != 1 || VAR_USERPUT != 0) ASGameVar_InputProbeOk = 0;
softUserPutOff();
if (VAR_USERPUT != -1) ASGameVar_InputProbeOk = 0;
softUserPutOn();
if (VAR_USERPUT != 0) ASGameVar_InputProbeOk = 0;
if (ASGameVar_InputProbeOk) {color("frozen")} else {color("wrong")}
delaySeconds(5);
userPutOn();
if (ASGameVar_InputProbeOk && VAR_USERPUT == 1) {color("ready")} else {color("wrong")}
"""


def make(compiler, output):
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    native = append_sequence_step(native, ROOM, PANEL, "Pull", "Spielvariable setzen",
                                  None, None, "var:InputProbeOk", 1)
    for verb, time_ in (("Pull",13),("Close",14)):
        native = append_sequence_step(native, ROOM, PANEL, verb, "Warten", None,None,None,time_)
    marked = 0
    def compiler_runner(args, **kwargs):
        nonlocal marked
        source = Path(args[-1])
        if Path(args[0]).name == "scc" and source.name in ("Service.scc","Service.compiler.scc"):
            text = source.read_text()
            assert text.count("delaySeconds(13);")==text.count("delaySeconds(14);")==1
            text = text.replace("delaySeconds(13);",GATE).replace("delaySeconds(14);",color("acted"))
            source.write_text(text)
            (output/"fixture-Service.scc").write_text(text)
            marked += 1
        return subprocess.run(args, **kwargs)
    archive=export_native_project(native,compiler,output/"trial.zip",runner=compiler_runner,story_raw=story)
    assert marked==1
    game=output/"game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000","tentacle.001","game-goal.json","project.json"):
            (game/name).write_bytes(linked.read(name))
    return game


def observe(output, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    def count(frame,key):
        return _measure(frame,AREA,MARKERS[key])[0]
    def press(verb):
        click(verb)
        click(PANELS["status"][2])
        subprocess.run(["xdotool","mousemove","10","10"],check=True,timeout=5)
    def seen(key, timeout=9):
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            img=screenshot()
            wrong=count(img,"wrong")
            assert wrong<40, "Native state witness failed"
            pixels=count(img,key)
            if pixels>=40:
                img.save(output/f"{key}.png")
                return pixels
            time.sleep(.048)
        img.save(output/f"{key}-missing.png")
        raise AssertionError(f"Native {key} marker not observed")
    click(PANELS["status"][2])
    time.sleep(2)
    assert all(count(screenshot(),k)<40 for k in MARKERS)
    press((399,552))  # Pull opens the five-second native gate.
    frozen=seen("frozen")
    press((232,565))  # Close must not dispatch its color-changing verb.
    until=time.monotonic()+1.5
    blocked=0
    while time.monotonic()<until:
        img=screenshot()
        assert count(img,"acted")<40 and count(img,"frozen")>=40
        blocked+=1
        time.sleep(.05)
    ready=seen("ready")
    assert count(screenshot(),"acted")<40, "The rejected input was queued"
    press((232,565))
    return {"frozen_pixels":frozen,"blocked_frames":blocked,"ready_pixels":ready,"acted_pixels":seen("acted")}


if __name__=="__main__":
    compiler,output=map(Path,sys.argv[1:3])
    output.mkdir(parents=True,exist_ok=True)
    game=make(compiler,output)
    result=play_station(game,output/"trace",game/"project.json",service_check_only=True,service_observer=observe)
    assert result["service_check_passed"]
    (output/"native-scene-input-gate.json").write_text(json.dumps(result["service_observation"],indent=2)+"\n")
