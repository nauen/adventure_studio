"""One real action emits a debugging marker, never a caption, in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from gradio_browser_v6_station_debug_checkpoint import MARKER
from replay_station_authored_animation_marker import click
from replay_station_v6_costume_preload import LINKED


def make_observer(debug):
    def observe(output, process):
        panel = PANELS["status"][2]
        logfile = output / "scummvm.log"
        def lines():
            return [line for line in logfile.read_text(errors="replace").splitlines() if MARKER in line]
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        def command(verb):
            click(verb)
            click(panel)
            subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

        click(panel)
        time.sleep(2)
        assert not lines(), "No checkpoint was activated yet"
        command((232, 565))  # Close: neighbouring ordinary action, no marker
        time.sleep(1)
        assert not lines(), "The other action emitted the checkpoint"
        baseline = frame()
        baseline.save(output / "checkpoint-before.png")
        command((399, 552))  # Pull: author-created checkpoint
        box = (192, 184, 832, 250)  # default speakerless text area
        deadline = time.monotonic() + (6 if debug else 2)
        witnessed = False
        while time.monotonic() < deadline:
            current = frame()
            assert ImageChops.difference(baseline.crop(box), current.crop(box)).getbbox() is None, "A debug line was drawn in the game"
            if lines():
                current.save(output / "checkpoint-after.png")
                witnessed = True
                break
            time.sleep(.052)
        dose = lines()
        if debug:
            assert witnessed and len(dose) == 1 and dose[0].endswith("DEBUG: " + MARKER), dose
        else:
            assert not witnessed and not dose, dose
        return {"diagnostic_enabled": debug, "marker_observed": witnessed, "marker_count": len(dose), "no_caption": True}
    return observe


def run(browser, output, exe):
    report=json.loads((browser/"browser-v6-station-debug-checkpoint.json").read_text())
    project, archive = browser/"station-debug-checkpoint.studio.json", browser/"adventure.zip"
    assert sha256(project.read_bytes()).hexdigest() == report["project_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game=output/"game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED,"game-goal.json","story.json"):
            (game/name).write_bytes(linked.read(name))
    assert {name: sha256((game/name).read_bytes()).hexdigest() for name in LINKED} == report["linked_sha256"]

    import shlex
    wrapper=output/"bin"
    wrapper.mkdir()
    self=wrapper/"scummvm"
    self.write_text(f'#!/bin/sh\nexec {shlex.quote(exe)} ${{ADVENTURE_DEBUG_FLAG:-}} --output-rate=44100 "$@"\n')
    self.chmod(0o755)
    os.environ["PATH"]=str(wrapper.resolve())+os.pathsep+os.environ["PATH"]
    observed=[]
    for debug in (False,True):
        os.environ["ADVENTURE_DEBUG_FLAG"] = "--debuglevel=3" if debug else "--debuglevel=-1"
        probe=play_station(game, output/("debug" if debug else "normal"), game/"project.json",
                           service_check_only=True, service_observer=make_observer(debug))
        assert probe["service_check_passed"]
        observed.append(probe["service_observation"])
    ends=play_station(game,output/"both-endings",game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output/"native-v6-station-debug-checkpoint.json").write_text(json.dumps({
        **report,"observed":observed,"both_endings_passed":True,"checkpoint_unchanged":True,
    },indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
