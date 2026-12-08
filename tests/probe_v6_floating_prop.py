"""Source-only native contract for a reusable room prop, not Studio acceptance."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, _walk_click, close_rgb, run
from adventure_studio.scumm_toolchain import compile_story_game

PROP = "ProbeBorrowedLamp"
FROM = (208, 72)
TO = (112, 80)
LAMP = (225, 80, 180)
SERVICE = (80, 105, 125)
CONTROL = (65, 88, 120)
ROOF = (400, 192)
SHOW = (85, 205, 150)
READ = (40, 240, 230)
NEGATIVE = (242, 165, 75)
XY = (192, 184)


def once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)


def native_only_hook(args, **kw):
    """Adjust two final source inputs in the probe, never the product exporter."""
    path = Path(args[-1])
    if path.name in ("Control.scc", "Service.scc"):
        source = path.read_text()
        if path.name == "Control.scc":
            source = once(source, "    object Tool {\n", f'''    object {PROP} {{
        x = {FROM[0]};
        y = {FROM[1]};
        w = 16;
        h = 16;
        name = "Prueflampe";
        states = {{ {{ 0, 0, "{PROP}.bmp" }} }};
        state = 1;
        verb(int vrb, int objA, int objB) {{
        case LookAt:
            setRoomColor(40,240,230,9);
            return;
        }}
    }}
    object Tool {{
''')
            with Image.open(path.with_name("Control.bmp")) as reference:
                image = Image.new("P", (16, 16), 7)
                palette = reference.getpalette()
                assert tuple(palette[21:24]) == LAMP
                image.putpalette(palette)
                image.save(path.with_name(f"{PROP}.bmp"))
        else:
            source = once(source, "room Control;\n", f"room Control;\nobject Control::{PROP};\n")
            marker = '            egoSay("Quittiert den Alarm am lokalen Kontrollpult.");\n            return;\n'
            coords = f"{TO[0]//8},{TO[1]//8}"
            source = once(source, marker, marker + f"""
        case Close:
            setRoomColor(242,165,75,9);
            drawObjectAt(Control::{PROP},{coords});
            return;
        case Open:
            setRoomColor(85,205,150,9);
            loadFlObject(Control::{PROP},Control);
            drawObjectAt(Control::{PROP},{coords});
            return;
""")
        path.write_text(source)
    return subprocess.run(args, **kw)


def pixel(point):
    return tuple(start + 2 * p for start, p in zip(XY, point, strict=True))


def witness(output, process):
    def take():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def lamp(image, point):
        x, y = pixel(point)
        return sum(count for count, value in image.crop((x,y,x+32,y+32)).getcolors(1024)
                   if close_rgb(value, LAMP, 9))

    def wait(label, predicate):
        end = time.monotonic() + 12
        while time.monotonic() < end:
            image = take()
            if predicate(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.08)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(label)

    def act(verb_xy, point):
        _click(*verb_xy)
        _click(*point)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def room(image, color):
        return close_rgb(image.getpixel((208,224)), color, 8)

    def empty(image):
        return lamp(image, TO) < 10 and lamp(image, FROM) < 10

    def shown(image):
        return lamp(image, TO) > 800 and lamp(image, FROM) < 10

    def center(point):
        return pixel(tuple(p+8 for p in point))

    assert empty(take())
    # Negative control on exactly the same resource ID: drawing alone doesn't load it.
    act((232,565), PANELS["status"][2])
    wait("no-draw-without-load", lambda f: empty(f) and close_rgb(f.getpixel(ROOF), NEGATIVE, 8))
    act((230,534), PANELS["status"][2])
    first = wait("appears-from-other-room", shown)
    assert close_rgb(first.getpixel(ROOF), SHOW, 8)
    act((335,534), center(TO))
    wait("foreign-look-verb-registered", lambda f: shown(f) and close_rgb(f.getpixel(ROOF), READ, 8))

    # Loading a room object is not relocating its declaration or holding it globally.
    _walk_click(240,400)
    wait("source-original-position-intact", lambda f: room(f, CONTROL) and lamp(f, FROM) > 800 and lamp(f, TO) < 10)
    _walk_click(768,400)
    wait("foreign-entry-needs-load-again", lambda f: room(f, SERVICE) and empty(f))
    # Wait until the physical Open label and the active room have settled.
    # A full screen color alone can arrive before input is enabled.
    marker = lambda f: close_rgb(f.getpixel(ROOF), SHOW, 8)
    act((230,534), PANELS["status"][2])
    deadline = time.monotonic() + 1.5
    while not marker(take()) and time.monotonic() < deadline:
        time.sleep(.08)
    if not marker(take()):
        assert room(take(), SERVICE) and empty(take())
        take().save(output / "return-input-not-yet-dispatched.png")
        act((230,534), PANELS["status"][2])
    wait("returned-open-actually-dispatched", marker)
    last = wait("reload-same-resource-without-duplicate", shown)
    return {"first": lamp(first, TO), "again": lamp(last, TO), "source_intact": True,
            "native_verb_reached": True, "nonpersistent": True}


def main(build, toolchain, out):
    out.mkdir(parents=True, exist_ok=True)
    game = compile_story_game(build, toolchain, out / "game", runner=native_only_hook)
    assert game == out / "game"
    report = run(game, out / "visual", build / "project.json",
                 service_check_only=True, service_observer=witness)
    assert report["service_check_passed"]
    (out / "floating-prop-report.json").write_text(json.dumps({
        "observation": report["service_observation"], "source_only": True,
        "linked_sha256": {file: sha256((game/file).read_bytes()).hexdigest()
                          for file in ("tentacle.000","tentacle.001")}
    },indent=2) + "\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
