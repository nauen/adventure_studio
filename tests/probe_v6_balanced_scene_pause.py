"""Source-only native contract for pausing other running scripts during a scene."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run
from adventure_studio.scumm_toolchain import compile_story_game

ROOF, NORMAL, RESERVED = (400,192), (208,224), (454,262)
NORMAL_BEFORE, RESERVED_BEFORE = (80,105,125), (74,81,91)
NORMAL_DONE, RESERVED_DONE = (245,105,35), (156,90,234)
FROZEN, RELEASED = (46,201,158), (240,210,61)


def native_only_hook(args, **kw):
    path = Path(args[-1])
    if path.name == "Service.scc":
        source = path.read_text()
        anchor = "    object AlarmPanel {\n"
        assert source.count(anchor)==1
        source = source.replace(anchor, '''    local script PauseOrdinaryTimer() {
        delaySeconds(2);
        setRoomColor(245,105,35,10);
    }
    local script PauseResistantTimer() {
        delaySeconds(3);
        setRoomColor(156,90,234,11);
    }
''' + anchor, 1)
        look = '            egoSay("Quittiert den Alarm am lokalen Kontrollpult.");\n            return;\n'
        assert source.count(look)==1
        arms = '''            setRoomColor(80,105,125,10);
            setRoomColor(74,81,91,11);
            startScript(0,PauseOrdinaryTimer,[]);
            startScript(1,PauseResistantTimer,[]);
'''
        source = source.replace(look, look + "        case Close:\n" + arms +
            "            return;\n        case Open:\n" + arms + '''            freezeUnfreeze(1);
            setRoomColor(46,201,158,9);
            delaySeconds(4);
            freezeUnfreeze(0);
            setRoomColor(240,210,61,9);
            return;
''', 1)
        path.write_text(source)
    return subprocess.run(args, **kw)


def witness(output, process):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def color(image, point, expected):
        return close_rgb(image.getpixel(point), expected,8)

    def wait(label, predicate):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            image = take()
            if predicate(image):
                image.save(output / (label + ".png"))
                return time.monotonic()
            time.sleep(.035)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(label)

    def click_panel(main_verb):
        _click(*main_verb)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    assert color(take(), NORMAL, NORMAL_BEFORE) and color(take(), RESERVED, RESERVED_BEFORE)
    click_panel((232,565))
    first = wait("ordinary-timer-when-not-paused", lambda f: color(f,NORMAL,NORMAL_DONE)
                 and color(f,RESERVED,RESERVED_BEFORE))
    second = wait("resistant-timer-when-not-paused", lambda f: color(f,RESERVED,RESERVED_DONE))

    click_panel((230,534))
    start = wait("both-timers-reset-and-scene-paused", lambda f: color(f,ROOF,FROZEN)
                 and color(f,NORMAL,NORMAL_BEFORE) and color(f,RESERVED,RESERVED_BEFORE))
    guarded = wait("resistant-completes-while-ordinary-is-paused", lambda f: color(f,ROOF,FROZEN)
                   and color(f,RESERVED,RESERVED_DONE) and color(f,NORMAL,NORMAL_BEFORE))
    thaw = wait("ordinary-has-not-elapsed-at-release", lambda f: color(f,ROOF,RELEASED)
                and color(f,NORMAL,NORMAL_BEFORE))
    after = wait("same-ordinary-timer-completes-after-release", lambda f: color(f,ROOF,RELEASED)
                 and color(f,NORMAL,NORMAL_DONE) and color(f,RESERVED,RESERVED_DONE))
    assert 0.3 < second-first < 2.4
    assert 1.5 < guarded-start < thaw-start < 7
    assert 1.0 < after-thaw < 4.0
    return {"control_gap":round(second-first,3), "resistant_after_freeze":round(guarded-start,3),
            "release_after_freeze":round(thaw-start,3), "ordinary_after_release":round(after-thaw,3)}


def main(build, toolchain, out):
    out.mkdir(parents=True, exist_ok=True)
    game = compile_story_game(build, toolchain, out / "game", runner=native_only_hook)
    report = run(game, out / "visual", build / "project.json", service_check_only=True, service_observer=witness)
    assert report["service_check_passed"]
    (out / "balanced-scene-pause-report.json").write_text(json.dumps({
        "observation":report["service_observation"], "source_only":True,
        "linked_sha256":{file:sha256((game/file).read_bytes()).hexdigest()
                         for file in ("tentacle.000","tentacle.001")}
    },indent=2)+"\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
