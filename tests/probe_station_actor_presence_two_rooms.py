"""Read one Actor's actual room while the original player route changes room."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import ImageGrab

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_station_probe import (
    ACTORS, HATCH_CLICK, PANELS, WINDOW_CLICK, _click, _measure,
    run as play_station, window_color_observation, window_indicators_visible,
)
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from station_actor_presence_two_rooms_contract import ACTOR, CASES, trial


SOURCE = "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"


def pull(target):
    _click(399, 552)
    time.sleep(.28)
    _click(*target)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)


def await_measure(output, process, label, observe):
    until = time.monotonic() + 8
    while time.monotonic() < until:
        assert process.poll() is None
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        ok, counts = observe(image)
        if ok:
            image.save(output / f"native-actor-room-{label}.png")
            return counts
        time.sleep(.18)
    image.save(output / f"native-actor-room-{label}-last.png")
    raise AssertionError(f"{label}: the stock image did not reach the expected marker: {counts}")


def service(output, process, restore_target=None):
    active_rgb, region, center = PANELS["status"]
    def frame(active):
        def observe(image):
            count = _measure(image, region, active_rgb)[0]
            cover = _measure(image, region, (60, 220, 90))[0]
            # In Service the original checkpoint already proved the Actor is drawn.
            # Confirm the Robot still has its original costume color in the room.
            rgb, actor_region, _, _ = ACTORS["robot"]
            robot = _measure(image, actor_region, rgb)[0]
            return ((count >= 512 and cover < 10 if active else count < 10 and cover >= 40)
                    and robot >= 500, {"active": count, "cover": cover, "robot": robot})
        return observe
    before = await_measure(output, process, "service-idle", frame(False))
    pull(center)
    present = await_measure(output, process, "service-actor-present", frame(True))
    pull(restore_target or center)
    after = await_measure(output, process, "service-restored", frame(False))
    return {"before": before, "present": present, "restored": after}


def airlock(output, process, activate_target=WINDOW_CLICK, check_target=HATCH_CLICK):
    def frame(phase):
        def observe(image):
            counts, parts = window_color_observation(image)
            return window_indicators_visible(counts, phase, False, parts), counts
        return observe
    before = await_measure(output, process, "airlock-idle", frame("idle"))
    pull(activate_target)
    control = await_measure(output, process, "airlock-activated-control", frame("active"))
    pull(check_target)
    absent = await_measure(output, process, "airlock-actor-absent", frame("idle"))
    return {"before": before, "active_control": control, "absent": absent}


def run(upstream, evidence):
    saved = author_project(EXAMPLE.read_text(), evidence / "source")
    assert sha256(saved.encode()).hexdigest() == SOURCE
    _, source = parse_studio_project(saved)
    document = parse_document(source)
    build = evidence / "build"
    resources = build / "resources"
    resources.mkdir(parents=True)
    (build / "project.json").write_text(source)
    export_document(document, resources)
    for room in CASES:
        input_file = resources / (room + ".scc")
        amended = trial(room, input_file.read_text())
        input_file.write_text(amended)
        (evidence / "source" / (room + "-actor-room-trial.scc")).write_text(amended)
    compiler = evidence / "scummc"
    shutil.copytree(upstream, compiler)
    game = compile_story_game(build, compiler, evidence / "game")
    shutil.rmtree(compiler)
    outcome = play_station(game, evidence / "gameplay", build / "project.json",
                           service_observer=service, airlock_pacing_observer=airlock)
    codes = [outcome.get("normal_native_ending_exit_code"), outcome.get("loaded_native_ending_exit_code")]
    assert outcome["passed"] and codes == [0, 0]
    (evidence / "stock-actor-presence-two-rooms.json").write_text(json.dumps({
        "passed": True, "actor": ACTOR, "scope": "Source-only, not a Studio authoring path",
        "service": outcome["service_observation"], "airlock": outcome["airlock_pacing_observation"],
        "ending_exit_codes": codes, "linked_sha256": {
            name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
