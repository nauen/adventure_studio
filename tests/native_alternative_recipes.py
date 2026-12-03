"""L09 native acceptance: actual alternative combinations and restored output."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import _run, color_mask
from adventure_studio.scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.story import Placement
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import add_inventory_recipe
from test_alternative_recipes import alternative_story, cycle_story

CASES = {
    "wire": (("Handle", "Wire", "Spare", "Glue"), ("Handle", "Wire"), ("Spare", "Glue")),
    "tape": (("Handle", "Tape", "Spare", "Glue"), ("Tape", "Handle"), ("Glue", "Spare")),
    "spare": (("Handle", "Wire", "Spare", "Glue"), ("Glue", "Spare"), ("Wire", "Handle")),
}


def author(output):
    for name, story in (("alternative", alternative_story()), ("cycle", cycle_story())):
        # Keep visible pickups in the same reachable row, independent of
        # their recipe declaration order and of hidden result objects.
        story = replace(story, placements=tuple(Placement(item.id, 120 + 32*index, 100)
                        for index, item in enumerate(i for i in story.items if i.role == "pickup")))
        if name == "alternative":
            raw = canonical_story_json(replace(story, recipes=story.recipes[:1]))
            for recipe in story.recipes[1:]:
                raw = add_inventory_recipe(raw, recipe.id, recipe.title,
                                           *recipe.ingredients, recipe.result_item_id, "", "").story_json
        else:
            raw = canonical_story_json(story)
        saved = canonical_studio_project(raw)
        story_raw, native = parse_studio_project(saved)
        if canonical_studio_project(story_raw, native) != saved:
            raise RuntimeError("Alternative recipe Studio roundtrip failed")
        directory = output / name
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "recipe.studio.json").write_text(saved, encoding="utf-8")
        (directory / "project.json").write_text(native, encoding="utf-8")
        export_document(parse_document(native), directory / "resources")


def replay(game, project_path, output, variant):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    room, = project.rooms
    hotspots = {h.id: h for h in room.hotspots if h.pickup}
    colors = {key: room.palette[h.sprite_pixels[0]] for key, h in hotspots.items()}
    owned = set()
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"variant": variant, "passed": False, "checks": []}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def center(h):
        return 192 + 2*h.x + h.width, 184 + 2*h.y + h.height

    def park():
        _run(["xdotool", "mousemove", "900", "650"])

    def wait(label, seconds=45):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Interpreter quit before {label}: {process.returncode}")
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            image.save(output / f"scummvm-{label}.png")
            if (close_rgb(image.getpixel((208,224)), room.palette[0], 8)
                    and all((color_mask(image, INVENTORY_REGION, rgb, 15).histogram()[255] >= 40)
                            == (key in owned) for key, rgb in colors.items())):
                report["checks"].append(label)
                return
            time.sleep(.25)
        raise RuntimeError(f"Alternative recipe inventory did not reach {label}: {sorted(owned)}")

    def pickup(item):
        click(328, 506)
        time.sleep(.3)
        click(*center(hotspots[item]))
        park()
        owned.add(item)
        wait(item + "-picked")

    def use_inventory(first, second, label, result=None):
        wait(label + "-before")
        centers = [authored_item_center(output, label + "-before", colors[item], inventory=True)
                   for item in (first, second)]
        click(408, 506)
        time.sleep(.3)
        for point in centers:
            click(*point)
            time.sleep(.3)
        park()
        if result is not None:
            owned.difference_update((first, second))
            owned.add(result)
        else:
            time.sleep(5)
        wait(label + "-after")
        time.sleep(5)

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
             f"--config={(output / 'scummvm.ini').resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", seconds=60)
            time.sleep(3)
            if variant == "cycle":
                for item in ("A", "B", "C", "D"):
                    pickup(item)
                use_inventory("A", "B", "seed", "Key")
                use_inventory("Key", "C", "convert", "Intermediate")
                use_inventory("D", "Intermediate", "restore", "Key")
            else:
                items, chosen, alternate = CASES[variant]
                for item in items:
                    pickup(item)
                use_inventory("Handle", "Spare", "wrong")
                use_inventory(*chosen, "selected", "Key")
                use_inventory(*alternate, "already-owned")
            wait("ready-to-end")
            icon = authored_item_center(output, "ready-to-end", colors["Key"], inventory=True)
            target = next(h for h in room.hotspots if h.id == "DoorLocalFinish")
            click(408, 506)
            time.sleep(.3)
            click(*icon)
            time.sleep(.3)
            click(*center(target))
            park()
            code = process.wait(timeout=45)
            if code != 0:
                raise RuntimeError(f"Native ending exited with {code}")
            report.update(passed=True, native_exit_code=code, remaining=sorted(owned))
        finally:
            (output / "alternative-recipe-report.json").write_text(json.dumps(report, indent=2) + "\n")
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
    elif len(sys.argv) == 5:
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        raise SystemExit("Usage: author OUTPUT | GAME PROJECT.json EVIDENCE wire|tape|spare|cycle")
