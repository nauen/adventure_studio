"""Use the exact editor-exported Lighthouse game, without rewriting it."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import _capture, _run, run as play_lighthouse
from adventure_studio.scumm_launch import authored_item_center, inventory_marker_pixels, scene_marker_pixels
from check_v6_named_native_inspection import extract


def run(output):
    archive = output / "game-430.zip"
    assert archive.read_bytes() == (output / "game-1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    with ZipFile(archive) as bundle:
        manifest = json.loads(bundle.read("game-goal.json"))
    recipe, = [r for r in manifest["fixture_combinations"]
               if tuple(i["item_id"] for i in r["ingredients"]) == ("ScrapMetal", "SpareSolder")]
    result_id = recipe["result"]["item_id"]
    alternate, = [r for r in manifest["fixture_combinations"]
                  if tuple(i["item_id"] for i in r["ingredients"]) == ("Wire", "ScrapMetal")]
    assert alternate["result"]["item_id"] == result_id
    markers = tuple(tuple(item["rgb"]) for item in (*recipe["ingredients"], recipe["result"]))
    assert len(set(markers)) == 3

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", ".16",
              "click", "1", "sleep", ".28"], timeout=5)

    def wait_for(folder, name, predicate, proc):
        until = time.monotonic() + 18
        while time.monotonic() < until:
            assert proc.poll() is None
            _capture(folder, name)
            if predicate(name):
                return name
            time.sleep(.15)
        raise AssertionError(f"{name}: {inventory_marker_pixels(folder, name, markers)}")

    def workshop(folder, proc, stage):
        if stage != "consumed":
            return None
        name = "new-recipe-before"
        _capture(folder, name)
        first = inventory_marker_pixels(folder, name, markers)
        assert max(first) < 10, first
        for index, rgb in enumerate(markers[:2]):
            center = authored_item_center(folder, name, rgb)
            click(328, 506)
            click(*center)
            name = wait_for(folder, f"new-recipe-picked-{index}",
                            lambda frame: inventory_marker_pixels(folder, frame, markers)[index] >= 40
                            and scene_marker_pixels(folder, frame, markers)[index] < 10, proc)
        held = inventory_marker_pixels(folder, name, markers)
        assert min(held[:2]) >= 40 and held[2] < 10, held
        pair = [authored_item_center(folder, name, rgb, inventory=True) for rgb in markers[:2]]
        click(408, 506)
        for center in pair:
            click(*center)
        name = wait_for(folder, "new-recipe-after",
                        lambda f: max(inventory_marker_pixels(folder, f, markers)[:2]) < 10
                        and inventory_marker_pixels(folder, f, markers)[2] >= 40, proc)
        return {"result": result_id, "before_use": held, "after_use": inventory_marker_pixels(folder, name, markers)}

    report = play_lighthouse(game, output / "native", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                             workshop_inventory_observer=workshop)
    assert report["passed"] and [report.get("uninterrupted_native_ending_exit_code"),
                                 report.get("loaded_native_ending_exit_code")] == [0, 0]
    observed = report["workshop_inventory_observation"]["consumed"]
    assert observed and observed["result"] == result_id
    (output / "native-named-recipe.json").write_text(json.dumps({
        "passed": True, "both_endings_passed": True, "observed": observed,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
