"""Research-only positional membership with actor ignoring box assignment."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from probe_station_actor_presence_two_rooms import await_measure
from replay_station_authored_actor_presence import actor_then_sound, service_with_reset
from station_assigned_walkbox_fixture_contract import prepare


def render_service(source):
    def insert(text, object_name, case):
        start = text.index(f"    object {object_name} {{")
        signature = "        verb(int vrb, int objA, int objB) {\n"
        position = text.index(signature, start)+len(signature)
        return text[:position]+case+text[position:]

    source = insert(source,"StatusPanel",'''        case Open:
            if(getActorRoom(SpeakerRobot) != VAR_ROOM) return;
            setCurrentActor(SpeakerRobot);
            setActorIgnoreBoxes();
            setCurrentActor(VAR_EGO);
            if(getActorWalkBox(SpeakerRobot) == 0) {
                if(isActorInBox(SpeakerRobot,2)) {
                    setObjectState(StatusPanel,0);
                } else {
                    setObjectState(StatusPanel,1);
                }
            }
            setCurrentActor(SpeakerRobot);
            setActorFollowBoxes();
            setCurrentActor(VAR_EGO);
            return;
''')
    return insert(source,"AlarmPanel",'''        case Close:
            setObjectState(StatusPanel,1);
            return;
''')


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


def before_alarm(output, process):
    old_presence = service_with_reset(output,process)
    before = marker(output,process,"box-right-before",False,True)
    invoke((230,534),"status")
    acted = marker(output,process,"box-right-after",True,True)
    invoke((232,565),"alarm")
    restored = marker(output,process,"box-right-restored",False,True)
    return {"before":before,"acted":acted,"restored":restored,"previous_actor_presence":old_presence}


def after_alarm(output, process):
    before = marker(output,process,"box-left-before",True,False)
    invoke((230,534),"status")
    acted = marker(output,process,"box-left-after",False,False)
    invoke((392,524),"status")
    restored = marker(output,process,"box-left-restored",True,False)
    return {"before":before,"acted":acted,"restored":restored}


def run(studio_file, scummc, output):
    saved = studio_file.read_bytes()
    assert sha256(saved).hexdigest()=="90b03226035a89648788fb4034a1f3a08bfe519ba840c40ee19ba7a7db61e465"
    output.mkdir(parents=True,exist_ok=True)
    story, raw = parse_studio_project(saved.decode())
    raw = prepare(raw)
    original = scumm_toolchain.inject_interaction_sequences
    def render(source, room, *args, **kw):
        full = original(source,room,*args,**kw)
        if room=="Service":
            full = render_service(full)
            (output/"Service-box-source-probe.scc").write_text(full)
        return full
    with patch.object(scumm_toolchain,"inject_interaction_sequences",render):
        archive=export_native_project(raw,scummc,output/"source-probe.zip",story_raw=story)
    game=output/"game"; game.mkdir()
    with ZipFile(archive) as z:
        for name in ("tentacle.000","tentacle.001","game-goal.json","project.json","story.json"):
            (game/name).write_bytes(z.read(name))
    replay=play_station(game,output/"gameplay",game/"project.json",
                        service_observer=before_alarm,post_alarm_observer=after_alarm,
                        airlock_pacing_observer=actor_then_sound)
    exits=[replay.get("normal_native_ending_exit_code"),replay.get("loaded_native_ending_exit_code")]
    assert replay["passed"] and exits==[0,0]
    (output/"geometric-walkbox-source-observation.json").write_text(json.dumps({
        "passed":True,"scope":"Source-only with corrected compiler; geometric membership while assigned slot is zero",
        "before_alarm":replay["service_observation"],"after_alarm":replay["post_alarm_observation"],
        "ending_exit_codes":exits
    },indent=2)+"\n")

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
