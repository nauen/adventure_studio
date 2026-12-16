"""Measure puzzle-time preservation and Escape on the exact browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, _walk_click, close_rgb, run

ROOF, TIMER = (400,192), (208,224)
ARMED, PAUSED, RELEASED = (40,175,235), (46,201,158), (240,210,61)
PENDING, EXPIRED = (80,105,125), (245,105,35)
COMPANION = (454,262)
COMPANION_PENDING, COMPANION_DONE = (74,81,91), (156,90,234)
PULL, OPEN, CLOSE = (399,552), (230,534), (232,565)


def observe(output, process, protected_cue=False):
    def take():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def tint(image, point, rgb):
        return close_rgb(image.getpixel(point),rgb,8)

    def wait(label, predicate):
        deadline=time.monotonic()+12
        while time.monotonic()<deadline:
            image=take()
            if predicate(image):
                image.save(output/(label+".png"))
                return time.monotonic()
            time.sleep(.045)
        image.save(output/(label+"-missing.png"))
        raise AssertionError(label)

    def act(verb):
        _click(*verb)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool","mousemove","10","10"],check=True,timeout=5)

    def arm_and_freeze(verb, label):
        act(CLOSE)
        armed=wait(label+"-armed",lambda i:tint(i,ROOF,ARMED) and tint(i,TIMER,PENDING))
        act(verb)
        paused=wait(label+"-paused",lambda i:tint(i,ROOF,PAUSED) and tint(i,TIMER,PENDING))
        assert paused-armed<2,"Selection took too long to leave the cue pending"
        return armed,paused

    def thaw_and_finish(label):
        released=wait(label+"-released",lambda i:tint(i,ROOF,RELEASED) and tint(i,TIMER,PENDING))
        ended=wait(label+"-original-timer-completes",lambda i:tint(i,ROOF,RELEASED) and tint(i,TIMER,EXPIRED))
        assert 1.4<ended-released<5,"Cue did not resume with its own remaining duration"
        return released,ended

    armed, paused=arm_and_freeze(OPEN,"normal")
    # Attempt a real repeat of Close while the scene is active. It must not
    # reset anything then or be replayed as a new timer after the scene.
    act(CLOSE)
    contrast = {}
    if protected_cue:
        assert tint(take(), COMPANION, COMPANION_PENDING)
        finished = wait("companion-completes-during-pause",
                        lambda i:tint(i,COMPANION,COMPANION_DONE) and tint(i,TIMER,PENDING) and tint(i,ROOF,PAUSED))
        assert 1.5 < finished-armed < 4.8
        contrast["companion_finishes_while_ordinary_paused_seconds"] = round(finished-armed, 3)
    deadline=armed+5.25
    checked=0
    while time.monotonic()<deadline:
        image=take()
        assert tint(image,ROOF,PAUSED) and tint(image,TIMER,PENDING)
        checked+=1
        time.sleep(.055)
    assert checked>=10
    image.save(output/"normal-timer-still-pending-beyond-deadline.png")
    cleared, ended=thaw_and_finish("normal")
    assert cleared-paused>5.5

    _, escaped=arm_and_freeze(PULL,"escape")
    time.sleep(1.0)
    subprocess.run(["xdotool","key","Escape"],check=True,timeout=5)
    fast, escape_end=thaw_and_finish("escape")
    assert fast-escaped<4.2,"Escape did not skip the same paused scene"
    _walk_click(240,400)
    wait("normal-input-is-restored-for-the-return",lambda i:tint(i,TIMER,(65,88,120)))
    return {"frozen_checks":checked,"normal_resume_seconds":round(ended-cleared,3),
            "escape_resumes_after_seconds":round(escape_end-fast,3),"escape_scene":round(fast-escaped,3),
            "normal_scene":round(cleared-paused,3),"normal_input_restored":True,**contrast}


def verify(browser, output, protected_cue=False):
    output.mkdir(parents=True,exist_ok=True)
    metadata=json.loads((browser/"chrome-pause.json").read_text())
    project, archive = browser/"station-pause.studio.json", browser/"adventure.zip"
    assert metadata["passed"] and metadata["fresh_reopen_width"]==430
    assert sha256(project.read_bytes()).hexdigest()==metadata["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest()==metadata["archive_sha256"]
    game=output/"game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000","tentacle.001","game-goal.json","project.json","story.json"):
            (game/name).write_bytes(linked.read(name))
    for name in ("tentacle.000","tentacle.001"):
        assert sha256((game/name).read_bytes()).hexdigest()==metadata["linked_sha256"][name]
    scoped=run(game,output/"pause",game/"project.json",service_check_only=True,
               service_observer=lambda folder, process: observe(folder, process, protected_cue))
    assert scoped["service_check_passed"]
    ends=run(game,output/"both-endings",game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output/"native-pause.json").write_text(json.dumps({
        **metadata,"observation":scoped["service_observation"],
        "both_endings_passed":True,"checkpoint_unchanged":True
    },indent=2)+"\n")


if __name__=="__main__":
    verify(*map(Path,sys.argv[1:3]), "--protected-cue" in sys.argv[3:])
