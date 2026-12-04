"""Observe both native walkbox variants in the exact Browser export."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station
from probe_station_actor_presence_two_rooms import await_measure
from replay_station_authored_actor_presence import actor_then_sound, service_with_reset


def marker(output, process, label, active, right_side):
    color, rect, _ = PANELS["status"]
    robot_color, robot_region, start, end = ACTORS["robot"]
    def measure(image):
        active_pixels, _ = _measure(image,rect,color)
        off_pixels, _ = _measure(image,rect,(60,220,90))
        pixels, x = _measure(image,robot_region,robot_color)
        marker_ok = (active_pixels >=512 and off_pixels<10 if active else active_pixels<10 and off_pixels>=40)
        actor_ok = pixels>=500 and x is not None and abs(x-(start if right_side else end))<=5
        return marker_ok and actor_ok, {"active":active_pixels,"cover":off_pixels,"robot_pixels":pixels,"robot_x":x}
    return await_measure(output,process,label,measure)


def invoke(verb, box):
    _click(*verb)
    time.sleep(.28)
    _click(*PANELS[box][2])
    subprocess.run(["xdotool","mousemove","813","232"],check=True,timeout=5)


def before_alarm(output, process, geometric=False):
    old_presence = service_with_reset(output,process)
    before = marker(output,process,"box-right-before",False,True)
    assignment = {}
    if geometric:
        # The same actor has one assigned box, and Close only succeeds in box 2.
        # Open then succeeds in the overlapping invisible box 3 by geometry.
        invoke((232,565),"status")
        assignment["assigned_box_2"] = marker(output,process,"box-two-assigned",True,True)
        invoke((232,565),"alarm")
        assignment["reset"] = marker(output,process,"box-two-reset",False,True)
    invoke((230,534),"status")
    acted = marker(output,process,"box-right-after",True,True)
    invoke((232,565),"alarm")
    restored = marker(output,process,"box-right-restored",False,True)
    return {"before":before,"acted":acted,"restored":restored,"previous_actor_presence":old_presence,
            **({"independent_assignment": assignment} if geometric else {})}


def after_alarm(output, process):
    before = marker(output,process,"box-left-before",True,False)
    invoke((230,534),"status")
    acted = marker(output,process,"box-left-after",False,False)
    invoke((392,524),"status")
    restored = marker(output,process,"box-left-restored",True,False)
    return {"before":before,"acted":acted,"restored":restored}


def run(output, geometric=False):
    mode = "geometric-walkbox" if geometric else "assigned-walkbox"
    browser=json.loads((output/f"browser-{mode}.json").read_text())
    saved=(output/f"station-{mode}.studio.json").read_bytes()
    assert browser["passed"] and browser["saved_sha256"]==sha256(saved).hexdigest()
    game=output/"game"; game.mkdir()
    with ZipFile(output/"adventure.zip") as z:
        for name in ("tentacle.000","tentacle.001","game-goal.json","project.json","story.json"):
            (game/name).write_bytes(z.read(name))
    linked={name:sha256((game/name).read_bytes()).hexdigest() for name in ("tentacle.000","tentacle.001")}
    assert linked==browser["linked_sha256"]
    replay=play_station(game,output/"gameplay",game/"project.json",
                        service_observer=lambda out, proc: before_alarm(out, proc, geometric),
                        post_alarm_observer=after_alarm,
                        airlock_pacing_observer=actor_then_sound)
    exits=[replay.get("normal_native_ending_exit_code"),replay.get("loaded_native_ending_exit_code")]
    assert replay["passed"] and exits==[0,0]
    (output/f"native-{mode}.json").write_text(json.dumps({
        "passed":True,"linked_sha256":linked,"before_alarm":replay["service_observation"],
        "after_alarm":replay["post_alarm_observation"],"airlock":replay["airlock_pacing_observation"],
        "ending_exit_codes":exits
    },indent=2)+"\n")

if __name__=="__main__":
    run(Path(sys.argv[1]), geometric="--geometric" in sys.argv[2:])
