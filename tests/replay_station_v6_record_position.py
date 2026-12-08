"""Play the exact downloaded data and witness stored coordinates before/after movement."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from gradio_browser_v6_record_position import MOVED, NEW_X, NEW_Y, OLD_X, OLD_Y, SAMPLED
from replay_station_v6_balanced_scene_pause import OPEN, CLOSE, PULL, ROOF


def observe(output, process):
    def act(verb):
        _click(*verb)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def verify(label, tint):
        want = bytes.fromhex(tint.removeprefix("#"))
        end = time.monotonic() + 10
        while time.monotonic() < end:
            assert process.poll() is None
            image=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(image.getpixel(ROOF), want, 8):
                image.save(output/(label+".png"))
                return
            time.sleep(.045)
        image.save(output/(label+"-missing.png"))
        raise AssertionError((label,image.getpixel(ROOF),tuple(want)))

    for label, verb, tint in (
        ("sample-before-moving",OPEN,SAMPLED),("initial-actor-x",(337,534),OLD_X),
        ("initial-object-y",PULL,OLD_Y),("move-both",CLOSE,MOVED),
        ("stored-actor-x-unchanged",(337,534),OLD_X),("stored-object-y-unchanged",PULL,OLD_Y),
        ("sample-after-moving",OPEN,SAMPLED),("new-actor-x",(337,534),NEW_X),("new-object-y",PULL,NEW_Y),
    ):
        act(verb)
        verify(label,tint)
    return {"stable_until_resample":True,"new_actor_x_branch":True,"new_object_y_branch":True}


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    b=json.loads((browser/"chrome-position.json").read_text())
    project, archive = browser/"saved.studio.json", browser/"adventure.zip"
    assert b["passed"] and b["fresh_reopen_width"]==430
    assert sha256(project.read_bytes()).hexdigest()==b["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest()==b["archive_sha256"]
    game=output/"game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000","tentacle.001","game-goal.json","project.json","story.json"):
            (game/name).write_bytes(linked.read(name))
    for name in ("tentacle.000","tentacle.001"):
        assert sha256((game/name).read_bytes()).hexdigest()==b["linked_sha256"][name]
    scoped=run(game,output/"probe",game/"project.json",service_check_only=True,service_observer=observe)
    assert scoped["service_check_passed"]
    ends=run(game,output/"both-endings",game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output/"native-position.json").write_text(json.dumps({
        **b,"proof":scoped["service_observation"],"both_endings_passed":True,
        "checkpoint_unchanged":True
    },indent=2)+"\n")


if __name__=="__main__":
    verify(*map(Path,sys.argv[1:]))
