"""Compare two queried object directions with separate native reference captions."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, run as play_station
from queued_game_actions_scenario import LINKED
from replay_station_cue_capture import VERBS

NOTICE = (388, 277, 829, 342)


def observe_object_direction(output, process):
    def region():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(NOTICE)

    def act(verb):
        _click(*VERBS[verb])
        time.sleep(.25)
        x, y = PANELS["status"][2]
        subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                        "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(predicate, desc, timeout=12):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            area = region()
            if predicate(area):
                return area
            time.sleep(.045)
        area.save(output / (desc + "-missing.png"))
        raise AssertionError(desc)

    def read(verb, label):
        before = region()
        act(verb)

        def mask(area):
            return ImageChops.difference(area, before).convert("L").point(lambda x: 255 if x >= 35 else 0)

        visible = await_frame(lambda area: mask(area).histogram()[255] > 170, label)
        visible.save(output / (label + ".png"))
        await_frame(lambda area: mask(area).histogram()[255] < 20, label + "-clear")
        return visible

    time.sleep(2)
    proofs = []
    for control, query, label in (("Open", "LookAt", "west-0"), ("Close", "Pull", "north-3")):
        literal = read(control, label + "-literal")
        actual = read(query, label + "-live")
        assert ImageChops.difference(literal, actual).getbbox() is None, label
        proofs.append(actual)
    assert ImageChops.difference(*proofs).getbbox() is not None, "A constant cannot represent both object directions"
    return {"west_zero_matches_literal": True, "north_three_matches_literal": True}


def run(output):
    meta = json.loads((output / "browser-object-direction.json").read_text())
    archive, saved, desktop = (output / name for name in ("adventure.zip", "object-direction.studio.json", "desktop.zip"))
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    result = play_station(game, output / "object-direction", game / "project.json",
                          service_check_only=True, service_observer=observe_object_direction)
    assert result["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-object-direction.json").write_text(json.dumps({
        **meta, **result["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
