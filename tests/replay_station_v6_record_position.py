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



def observe_return(output, process, walk=False):
    from adventure_studio.scumm_dialogue_probe import actor_color_component
    from adventure_studio.scumm_station_probe import ACTORS
    from gradio_browser_v6_record_position import RETURN_PENDING

    first_y = None

    def act(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def verify_position(label, position, tint=None, timeout=9):
        nonlocal first_y
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            assert process.poll() is None
            image=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            area, center = actor_color_component(image,(192,315,832,451),ACTORS["robot"][0],18)
            if center and area>=500:
                x = (center[0]-192)/2
                if first_y is None and abs(x-288)<=1:
                    first_y = center[1]
                actual = (x,135+(center[1]-first_y)/2) if first_y is not None else None
                if (actual and max(abs(actual[i]-position[i]) for i in range(2))<=1
                        and (tint is None or close_rgb(image.getpixel(ROOF), bytes.fromhex(tint[1:]),8))):
                    image.save(output/(label+".png"))
                    return time.monotonic()
            time.sleep(.045)
        image.save(output/(label+"-missing.png"))
        raise AssertionError((label,position,center,area))

    def verify_motion_frame(label, low, high, timeout=9):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            assert process.poll() is None
            image=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            area, center = actor_color_component(image,(192,315,832,451),ACTORS["robot"][0],18)
            if center and area>=500 and low < (center[0]-192)/2 < high:
                image.save(output/(label+".png"))
                return (center[0]-192)/2
            time.sleep(.025)
        image.save(output/(label+"-missing.png"))
        raise AssertionError((label,low,high,center,area))

    verify_position("original",(288,135))
    act(OPEN); verify_position("first-position-sampled",(288,135),SAMPLED)
    act(CLOSE); verify_position("relocated",(220,116),MOVED)
    act(PULL); start = verify_position("normal-return-pending",(220,116),RETURN_PENDING)
    first_walk_x = verify_motion_frame("first-path-intermediate",228,278) if walk else None
    reached = verify_position("first-recorded-position-restored",(288,135),RETURN_PENDING)
    assert reached-start>2.8

    act(CLOSE); verify_position("moved-before-invalid-test",(220,116),MOVED)
    act((337,534)); verify_position("invalid-X-selected",(220,116),OLD_Y)
    act(PULL); verify_position("invalid-request-recognized",(220,116),RETURN_PENDING)
    time.sleep(4.5)
    verify_position("invalid-request-leaves-position-unchanged",(220,116),RETURN_PENDING)

    act(OPEN); verify_position("second-position-sampled",(220,116),SAMPLED)
    act(OPEN,"alarm"); verify_position("moved-to-third-position",(100,96),NEW_X)
    act(PULL); skip = verify_position("second-return-pending",(100,96),RETURN_PENDING)
    time.sleep(.6)
    subprocess.run(["xdotool","key","Escape"],check=True,timeout=5)
    escape_walk_x = verify_motion_frame("escape-path-intermediate",112,206,timeout=3.2) if walk else None
    early = verify_position("escape-restores-new-measurement",(220,116),RETURN_PENDING,timeout=4.0 if walk else 3.0)
    assert early-skip<(4.8 if walk else 3.1)
    return {"first_restored":[288,135],"second_restored_on_escape":[220,116],
            "invalid_retained":[220,116],"normal_seconds":round(reached-start,3),
            "escape_seconds":round(early-skip,3),
            **({"first_walk_intermediate_x":first_walk_x,"escape_walk_intermediate_x":escape_walk_x} if walk else {})}


def observe_distance(output, process):
    from gradio_browser_v6_record_position import RETURN_PENDING

    def act(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def verify_tint(label, tint, timeout=8):
        end = time.monotonic() + timeout
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if close_rgb(frame.getpixel(ROOF), bytes.fromhex(tint[1:]), 8):
                frame.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.045)
        frame.save(output / (label + "-missing.png"))
        raise AssertionError((label, frame.getpixel(ROOF), tint))

    act(CLOSE); verify_tint("first-point", MOVED)
    act(PULL); verify_tint("measure-first", RETURN_PENDING)
    time.sleep(4.5)
    act(CLOSE, "alarm"); verify_tint("max-distance-40", OLD_X)
    act(OPEN); verify_tint("second-point", SAMPLED)
    act(PULL); verify_tint("measure-second", RETURN_PENDING)
    time.sleep(4.5)
    act(CLOSE, "alarm"); verify_tint("max-distance-55", OLD_Y)
    act((337, 534)); verify_tint("invalid-point", NEW_Y)
    act(PULL); verify_tint("invalid-point-sampled", RETURN_PENDING)
    time.sleep(4.5)
    act(CLOSE, "alarm"); verify_tint("invalid-keeps-55", OLD_Y)
    act(CLOSE); verify_tint("first-point-again", MOVED)
    act(PULL); start = verify_tint("before-escape", RETURN_PENDING)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    time.sleep(.35)
    act(CLOSE, "alarm")
    done = verify_tint("escape-commits-40", OLD_X, timeout=2.2)
    assert done - start < 3.2
    return {"first_distance": 40, "second_distance": 55, "invalid_retained": 55,
            "escape_distance": 40, "escape_seconds": round(done - start, 3)}


def observe_image_geometry(output, process):
    from adventure_studio.scumm_station_probe import ITEMS
    from gradio_browser_v6_record_position import GEOMETRY_RETAINED, GEOMETRY_MOVED_X, GEOMETRY_MOVED_Y

    look = (337, 534)

    def act(verb, panel="status"):
        _click(*verb)
        _click(*PANELS[panel][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def wait(label, matches):
        end = time.monotonic() + 10
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            if matches(frame):
                frame.save(output / (label + ".png"))
                return
            time.sleep(.045)
        frame.save(output / (label + "-missing.png"))
        raise AssertionError((label, frame.getpixel(ROOF)))

    def tint(label, color):
        wanted = bytes.fromhex(color[1:])
        wait(label, lambda frame: close_rgb(frame.getpixel(ROOF), wanted, 8))

    act(OPEN); tint("sample-original", SAMPLED)
    act(look); tint("original-image-origin", OLD_X)
    act(PULL); tint("original-image-size", OLD_Y)
    act(CLOSE); tint("door-moved", MOVED)
    act(look); tint("original-reading-persisted", OLD_X)
    act(OPEN); tint("sample-moved", SAMPLED)
    act(look); tint("moved-image-origin", NEW_X)

    _click(328, 506)
    _click(*ITEMS["relay"][2])

    def inventory_relay(frame):
        from adventure_studio.scumm_station_probe import _measure, INVENTORY_REGION
        return _measure(frame, INVENTORY_REGION, ITEMS["relay"][0])[0] > 45

    wait("relay-in-inventory", inventory_relay)
    act(OPEN, "alarm"); tint("state-before-missing-object-read", MOVED)
    act(OPEN); tint("attempt-to-sample-picked-up-relay", SAMPLED)
    act(PULL); tint("picked-up-object-retains-old-size", GEOMETRY_RETAINED)
    return {"original_image_origin": [296, 100], "moved_image_origin": [GEOMETRY_MOVED_X, GEOMETRY_MOVED_Y],
            "image_size": [16, 16], "absent_object_preserved": [67, 71]}


def verify(browser, output, restore=False, walk=False, distance=False, geometry=False):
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
    observer = observe_image_geometry if geometry else observe_distance if distance else (lambda root, process: observe_return(root, process, walk)) if restore or walk else observe
    scoped=run(game,output/"probe",game/"project.json",service_check_only=True,service_observer=observer)
    assert scoped["service_check_passed"]
    ends=run(game,output/"both-endings",game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output/"native-position.json").write_text(json.dumps({
        **b,"proof":scoped["service_observation"],"both_endings_passed":True,
        "checkpoint_unchanged":True
    },indent=2)+"\n")


if __name__=="__main__":
    verify(*map(Path,sys.argv[1:3]), "--restore" in sys.argv[3:], "--walk" in sys.argv[3:], "--distance" in sys.argv[3:],
           "--geometry" in sys.argv[3:])
