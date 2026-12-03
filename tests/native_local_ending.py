"""L07.3: author local and passage endings and complete them in stock ScummVM."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import _fixed_room_ego_position, _push_terminal, _run, _walk_click, color_mask
from adventure_studio.scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Chapter, Item, Placement, Puzzle, Scene, Story
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step

MARKERS = {"Rescue": (35, 75, 110), "Shelter": (100, 100, 120)}


def author(output):
    for required in ((), ("Key",), ("Key", "Badge")):
        story = Story(chapters=(Chapter("Intro", "Rescue", "Complete the rescue"),),
                      scenes=(Scene("Rescue", "Intro", "Rescue", "Rescue room"),),
                      characters=(),
                      items=tuple(Item(i, i, i, "Rescue") for i in required),
                      puzzles=(Puzzle("Finish", "Rescue completed", "Rescue", required),),
                      starting_scene_id="Rescue", final_puzzle_id="Finish",
                      placements=tuple(Placement(item, 200 + index * 26, 100)
                                       for index, item in enumerate(required)))
        write_project(story, output / str(len(required)))

    story = Story(chapters=(Chapter("Intro", "Rescue", "Complete the rescue"),),
                  scenes=(Scene("Rescue", "Intro", "Rescue", "Rescue room"),
                          Scene("Shelter", "Intro", "Shelter", "Shelter room")),
                  characters=(),
                  items=(Item("Key", "Key", "Collect after visiting the shelter", "Rescue"),),
                  puzzles=(Puzzle("VisitShelter", "Visit shelter", "Rescue", (), "Shelter"),
                           Puzzle("Finish", "Rescue completed", "Shelter", ("Key",))),
                  starting_scene_id="Rescue", final_puzzle_id="Finish",
                  placements=(Placement("Key", 200, 100),))
    write_project(story, output / "local-multiroom")

    for returning in (False, True):
        origin, destination = ("Shelter", "Rescue") if returning else ("Rescue", "Shelter")
        required = () if returning else ("Key", "Badge")
        story = Story(chapters=(Chapter("Intro", "Rescue", "Complete the rescue"),),
                      scenes=(Scene("Rescue", "Intro", "Rescue", "Rescue room"),
                              Scene("Shelter", "Intro", "Shelter", "Shelter room")),
                      characters=(),
                      items=(*tuple(Item(i, i, i, origin) for i in required),
                             *((Item("Switch", "Switch", "Enable the final passage", origin, "decoration"),)
                               if returning else ())),
                      puzzles=(Puzzle("VisitShelter", "Visit shelter", "Rescue", (), "Shelter"),
                               Puzzle("VisitRescue", "Visit rescue", "Shelter", (), "Rescue"),
                               Puzzle("Finish", "Rescue completed", origin, required, destination)),
                      starting_scene_id="Rescue", final_puzzle_id="Finish",
                      placements=tuple(Placement(item, 200 + index * 26, 100)
                                       for index, item in enumerate(required)))
        write_project(story, output / ("passage-return" if returning else "passage-locked"),
                      guarded=returning)


def write_project(story, directory, guarded=False):
    raw = canonical_story_json(story)
    _, native = parse_studio_project(canonical_studio_project(raw))
    if guarded:
        native = append_sequence_step(native, "Shelter", "Switch", "Push",
                                      "Spielvariable setzen", None, None, "var:FinalReady", 1)
        native = append_sequence_step(native, "Shelter", "DoorRouteFinish", "WalkTo",
                                      "Warten", None, None, None, 1,
                                      condition_target="var:FinalReady", condition_state=1)
    document = parse_document(native)
    backgrounds = tuple(replace(room, authored_background=True,
                                palette=(MARKERS[room.name], *room.palette[1:]),
                                pixels=bytes(1 if y >= 150 else 0
                                             for y in range(room.geometry.room_height)
                                             for _ in range(room.geometry.room_width)))
                        for room in document.rooms)
    saved = canonical_studio_project(raw, canonical_json(replace(document, rooms=backgrounds)))
    story_raw, native = parse_studio_project(saved)
    if canonical_studio_project(story_raw, native) != saved:
        raise RuntimeError("Ending Studio project failed roundtrip")
    project = parse_document(native)
    if project.interaction_sequences != document.interaction_sequences:
        raise RuntimeError("Studio roundtrip changed the generated final action")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "local.studio.json").write_text(saved, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(project, directory / "resources")


def replay(game, project_path, output):
    document = parse_document(project_path.read_text(encoding="utf-8"))
    rooms = {room.name: room for room in document.rooms}
    ending, = (item for item in document.interaction_sequences if item.story_generated)
    guarded = any(item.verb == "WalkTo" and not item.story_generated
                  for item in document.interaction_sequences)
    room = rooms[ending.room]
    current = document.rooms[0].name
    passage = ending.verb == "WalkTo"
    target = next(h for h in room.hotspots if h.id == ending.hotspot_id)
    pickups = {h.id: h for r in document.rooms for h in r.hotspots if h.pickup}
    pickup_rooms = {h.id: r.name for r in document.rooms for h in r.hotspots if h.pickup}
    required = tuple(pickups)
    colors = {key: rooms[pickup_rooms[key]].palette[h.sprite_pixels[0]] for key, h in pickups.items()}
    owned = set()
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"passed": False, "required": required, "checks": []}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def center(h):
        return 192 + 2*h.x + h.width, 184 + 2*h.y + h.height

    def park():
        _run(["xdotool", "mousemove", "900", "650"])

    def capture(label):
        if process.poll() is not None:
            raise RuntimeError(f"Interpreter quit before {label}: {process.returncode}")
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        image.save(output / f"scummvm-{label}.png")
        return image

    def room_visible(image):
        return all(close_rgb(image.getpixel(p), MARKERS[current], 8)
                   for p in ((208, 224), (400, 224), (600, 224)))

    def matches(image):
        return room_visible(image) and all(
            (color_mask(image, INVENTORY_REGION, rgb, 15).histogram()[255] >= 40)
            == (key in owned) for key, rgb in colors.items())

    def wait(label, predicate=matches, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if predicate(capture(label)):
                report["checks"].append(label)
                return
            time.sleep(.25)
        raise RuntimeError(f"Local ending did not reach {label}")

    def approach(label, hotspot=target):
        def at_target(image):
            x, y = _fixed_room_ego_position(output / f"scummvm-{label}.png")
            return matches(image) and x is not None and y is not None and abs(x-hotspot.x)<=12 and abs(y-hotspot.y)<=12
        wait(label, at_target)

    def use(key, label):
        wait(label)
        icon = authored_item_center(output, label, colors[key], inventory=True)
        click(408, 506)
        time.sleep(.3)
        click(*icon)
        time.sleep(.3)
        click(*center(target))
        park()

    def walk_target():
        _walk_click(*center(target))
        park()

    def travel(identifier, label):
        nonlocal current
        door = next(h for h in rooms[current].hotspots if h.id == identifier)
        _walk_click(*center(door))
        park()
        current = door.exit_destination
        wait(label)
        time.sleep(2)
        wait(label + "-still-running")

    def open_target():
        click(238, 534)
        time.sleep(.3)
        click(*center(target))
        park()

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
             f"--config={(output / 'scummvm.ini').resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", seconds=60)
            time.sleep(3)
            wait("no-implicit-ending")
            if passage:
                travel("DoorRouteVisitShelter", "alternate-entry")
                travel("DoorRouteVisitRescue", "alternate-return")
                if current != room.name:
                    travel("DoorRouteVisitShelter", "final-origin")
            multiroom_local = not passage and current != room.name
            if multiroom_local:
                travel("DoorRouteVisitShelter", "local-ending-room-before-pickup")
            if required:
                (walk_target if passage else open_target)()
                approach("locked-open-approached")
                time.sleep(5)
                wait("locked-open-denied")
                for index, key in enumerate(required):
                    item = pickups[key]
                    if multiroom_local and current != pickup_rooms[key]:
                        travel("BackRouteVisitShelter", "return-for-remote-item")
                    click(328, 506)
                    time.sleep(.3)
                    click(*center(item))
                    park()
                    owned.add(key)
                    wait(key + "-picked")
                    if multiroom_local and current != room.name:
                        travel("DoorRouteVisitShelter", "return-with-remote-item")
                    if index < len(required) - 1:
                        use(required[0], "incomplete-use")
                        approach("incomplete-approached")
                        time.sleep(8)
                        wait("incomplete-denied")
                        if passage:
                            walk_target()
                            approach("incomplete-walk-approached")
                            time.sleep(3)
                            wait("incomplete-walk-denied")
                if len(required) > 1:
                    use(required[-1], "wrong-operand")
                    approach("wrong-operand-approached")
                    time.sleep(8)
                    wait("wrong-operand-denied")
                    if passage:
                        walk_target()
                        approach("wrong-operand-walk-approached")
                        time.sleep(3)
                        wait("wrong-operand-walk-denied")
                use(required[0], "complete-inventory")
                if passage:
                    approach("complete-use-approached")
                    time.sleep(5)
                    wait("unlocked-without-ending")
                    walk_target()
            else:
                if guarded:
                    walk_target()
                    approach("authored-guard-approached")
                    time.sleep(3)
                    wait("authored-guard-denied")
                    switch = next(h for h in room.hotspots if h.id == "Switch")
                    _push_terminal(*center(switch))
                    approach("switch-approached", switch)
                    time.sleep(2)
                    wait("switch-operated")
                (walk_target if passage else open_target)()
            # No host quit or terminate until the actual native shutdown.
            try:
                code = process.wait(timeout=45)
            except subprocess.TimeoutExpired as error:
                capture("ending-timeout")
                raise RuntimeError("Native local final action did not end the game") from error
            if code != 0:
                raise RuntimeError(f"Native local final action exited with {code}")
            report["native_exit_code"] = code
            report["checks"].append("native-shutdown")
            report["passed"] = True
        finally:
            (output / "local-ending-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    elif len(sys.argv) == 4:
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        raise SystemExit("Usage: author OUTPUT | GAME PROJECT.json EVIDENCE")
