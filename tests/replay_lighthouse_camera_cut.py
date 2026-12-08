"""Play the exact linked browser export and observe cut, pan, settle and Escape."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_lighthouse
from adventure_studio.scumm_project import parse_document
from lighthouse_camera_cut_oracle import HarborViewport


def observe_cut(viewport, output, process, door):
    def begin():
        _click(414, 534)  # Push
        time.sleep(.25)
        _click(*door)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def await_x(target, label, timeout=10):
        trace = []
        end = time.monotonic() + timeout
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
            value = viewport.read(frame)
            if value is not None and (not trace or value != trace[-1]):
                trace.append(value)
            if value == target:
                frame.save(output / f"camera-cut-{label}.png")
                return trace
        frame.save(output / f"camera-cut-{label}-last.png")
        raise AssertionError(f"{label}: expected camera X={target}, measured {trace}")

    await_x(160, "baseline")
    begin()
    cut = await_x(480, "first")
    pan = await_x(240, "pan")
    end = await_x(160, "normal-end")
    assert set(cut) <= {160, 480}, cut
    assert len({x for x in pan if 240 < x < 480}) >= 3, pan
    assert set(end) <= {240, 160}, end
    begin()
    await_x(480, "before-escape")
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    skipped = await_x(160, "escape-end", timeout=2.5)
    assert set(skipped) <= {480, 160}, skipped
    return {"first-cut": cut, "pan": pan, "last-cut": end, "escape-end": skipped}


def observe_saved(viewport, output, process, door):
    def begin():
        _click(414, 534)
        time.sleep(.25)
        _click(*door)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def await_x(target, label, timeout=7, previous=None):
        trace = []
        end = time.monotonic() + timeout
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
            value = viewport.read(frame)
            if value is not None and (not trace or value != trace[-1]):
                trace.append(value)
            if value == target:
                frame.save(output / f"camera-saved-{label}.png")
                assert previous is None or set(trace) <= {previous,target}, trace
                return trace
        frame.save(output / f"camera-saved-{label}-last.png")
        raise AssertionError((label,target,trace))

    await_x(160,"baseline")
    begin()
    right = await_x(480,"first",previous=160)
    start = time.monotonic()
    center = await_x(240,"second",previous=480)
    elapsed = time.monotonic() - start
    assert elapsed > 3.2, elapsed  # cross the invalid target plus its two-second hold
    left = await_x(160,"normal-final",previous=240)
    begin()
    await_x(480,"before-escape",previous=160)
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    start = time.monotonic()
    skipped = await_x(160,"escape-final",timeout=1.8)
    assert time.monotonic() - start < 1.8
    return {"first":right,"second":center,"invalid_retained":True,"normal_final":left,"escape_final":skipped}


def observe_saved_pan(viewport, output, process, door):
    def begin():
        _click(414, 534)
        time.sleep(.25)
        _click(*door)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def await_frame(matches, label, timeout=9):
        trace = []
        end = time.monotonic() + timeout
        while time.monotonic() < end and process.poll() is None:
            frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
            value = viewport.read(frame)
            if value is not None and (not trace or value != trace[-1]):
                trace.append(value)
            if value is not None and matches(value):
                frame.save(output / f"camera-saved-pan-{label}.png")
                return trace
        raise AssertionError((label, trace))

    await_frame(lambda x: x == 160, "baseline")
    begin()
    right = await_frame(lambda x: x == 480, "right")
    assert len({x for x in right if 160 < x < 480}) >= 3, right
    assert right == sorted(right), right
    start = time.monotonic()
    left = await_frame(lambda x: x == 160, "normal-final")
    assert set(left) == {480, 160} and time.monotonic() - start > 3.2, left
    begin()
    moving = await_frame(lambda x: 200 <= x < 440, "before-escape")
    subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=5)
    skipped = await_frame(lambda x: x == 160, "escape-final", timeout=3.5)
    return {"pan": right, "normal_final": left, "moving_before_escape": moving, "escape_final": skipped}


def run(evidence, *, observer=observe_cut, proof="camera-cut"):
    browser = json.loads((evidence / f"browser-{proof}.json").read_text())
    saved = evidence / f"lighthouse-{proof}.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    if proof in ("camera-saved", "camera-saved-pan"):
        assert browser["reopen_width"] == 430
        assert sha256((evidence / "adventure.zip").read_bytes()).hexdigest() == browser["archive_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    doc = parse_document((game / "project.json").read_text())
    viewport = HarborViewport(next(r for r in doc.rooms if r.name == "Harbor"))
    result = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45),
                             bound_actor_region=(192, 184, 832, 472),
                             harbor_observer=lambda *args: observer(viewport, *args))
    ends = [result.get("uninterrupted_native_ending_exit_code"),
            result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and ends == [0, 0]
    (evidence / f"native-{proof}.json").write_text(json.dumps({
        "passed": True, "ending_exit_codes": ends, "linked_sha256": hashes,
        "camera_traces": result["harbor_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    if "--saved-pan" in sys.argv[2:]:
        run(Path(sys.argv[1]), observer=observe_saved_pan, proof="camera-saved-pan")
    elif "--saved" in sys.argv[2:]:
        run(Path(sys.argv[1]), observer=observe_saved, proof="camera-saved")
    else:
        run(Path(sys.argv[1]))
