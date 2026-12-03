"""Use the exact Chrome-exported Lighthouse game to check the flagged side strip."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from .scumm_dialogue_probe import (
    _capture, _click, _fixed_room_ego_position, _lighthouse_dialogue_actor_center, _run, _walk_click,
)
from .scumm_launch import (
    authored_item_center, close_rgb, colored_item_pixels, door_center, door_pixels, door_state_pixels,
    open_door_center, scene_pixel,
)
from .scumm_project import parse_document
from .scumm_walkbox_flags_probe import linked_box_data


_FUSE_ROOM = "Workshop"
_REWARD = (255, 220, 75)
_NPC = (195, 40, 45)
_VIEW = (192, 184, 832, 472)


def run(evidence: Path) -> dict:
    report_file = evidence / "native-walkbox-flags.json"
    report_file.unlink(missing_ok=True)
    browser = json.loads((evidence / "browser-walkbox-flags.json").read_text())
    if (browser.get("passed") is not True or browser.get("room") != _FUSE_ROOM
            or browser.get("index") != 2 or browser.get("flags") != 0xC8):
        raise ValueError("The saved Chrome flag authoring report is missing")
    output = evidence / "gameplay"
    output.mkdir(exist_ok=True)
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            payload = archive.read(name)
            (game / name).write_bytes(payload)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = hashlib.sha256(payload).hexdigest()
    if hashes != browser.get("linked_sha256"):
        raise ValueError("Native game files are not identical to the downloaded Chrome export")
    document = parse_document((game / "project.json").read_text())
    harbor = next(r for r in document.rooms if r.name == "Harbor")
    workshop = next(r for r in document.rooms if r.name == _FUSE_ROOM)
    main, side = workshop.walkboxes
    if (main.corners != ((40, 80), (296, 80), (296, 145), (40, 145))
            or side.corners != ((0, 80), (40, 80), (40, 145), (0, 145))
            or side.flags != 0xC8 or workshop.box_routes != ((0, None, None), (None, 1, 2), (None, 1, 2))):
        raise ValueError("Native project does not contain the intended connected side strip")
    linked = linked_box_data((game / "tentacle.001").read_bytes())
    if linked["flags"] != 0xC8:
        raise ValueError("Linked Studio export lost the authored raw flag byte")
    report = {"passed": False, "linked_sha256": hashes, "linked_flags": linked["flags"]}
    log = (output / "scummvm-flags.log").open("w", encoding="utf-8")
    process = subprocess.Popen(
        ["scummvm", f"--path={game.resolve()}", "tentacle"],
        stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
    try:
        def wait(label, predicate, timeout=30):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"ScummVM exited while reaching {label}")
                _capture(output, label)
                if predicate(label):
                    return
                time.sleep(0.3)
            raise RuntimeError(f"Lighthouse flag check did not reach {label}: {report}")

        def harbor_ready(label):
            return close_rgb(scene_pixel(output, label), (70, 130, 190)) and (
                _lighthouse_dialogue_actor_center(output, label, _NPC, _VIEW) is not None)

        wait("harbor-ready", harbor_ready, timeout=75)
        npc = _lighthouse_dialogue_actor_center(output, "harbor-ready", _NPC, _VIEW)
        _click(330, 560)
        time.sleep(0.25)
        _click(*npc)
        wait("harbor-key", lambda label: colored_item_pixels(output, label, _REWARD, inventory=True) >= 40)
        # This Lighthouse path grants a key without a blocking subtitle.
        # Scene colors and moving actors can match the general caption mask;
        # use the actual closed passage and visible inventory instead.
        _run(["xdotool", "mousemove", "10", "10"])
        wait("harbor-use", lambda label: harbor_ready(label)
             and colored_item_pixels(output, label, _REWARD, inventory=True) >= 40
             and door_state_pixels(output, label)[0] >= 40)
        for point in ((408, 506),
                      authored_item_center(output, "harbor-use", _REWARD, inventory=True),
                      door_center(output, "harbor-use")):
            _click(*point)
            time.sleep(0.3)
        wait("harbor-open", lambda label: door_state_pixels(output, label)[1] >= 40)
        _walk_click(*open_door_center(output, "harbor-open"))
        wait("workshop-arrival", lambda label: close_rgb(scene_pixel(output, label), (120, 70, 180))
             and door_pixels(output, label) >= 40)

        def walk_and_settle(label, requested, expected):
            _walk_click(192 + 2 * requested, 424)
            _run(["xdotool", "mousemove", "10", "10"])
            def actor_at(frame):
                x, y = _fixed_room_ego_position(output / f"scummvm-{frame}.png")
                return (x is not None and y is not None and abs(x - expected) <= 8
                        and abs(y - 120) <= 10
                        and close_rgb(scene_pixel(output, frame), (120, 70, 180)))
            wait(label, actor_at)
            time.sleep(1.5)
            _capture(output, label)
            if not actor_at(label):
                raise RuntimeError(f"Ego did not stay at the expected point: {label}")
            return _fixed_room_ego_position(output / f"scummvm-{label}.png")

        report["side_target_stops_at_main_boundary"] = walk_and_settle("side-blocked", 4, 40)
        report["ordinary_path_retained"] = walk_and_settle("main-path", 100, 100)
        if any(hashlib.sha256((game / name).read_bytes()).hexdigest() != before
               for name, before in hashes.items()):
            raise RuntimeError("Linked game changed during flag validation")
        report["passed"] = True
        return report
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        log.close()
        report_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m adventure_studio.scumm_lighthouse_walkbox_flags_probe EVIDENCE")
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
