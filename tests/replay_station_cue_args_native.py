"""Research only: distinguish captured SCUMM v6 locals from reading a live global."""
import json
from hashlib import sha256
import os
from pathlib import Path
from subprocess import run
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project
from station_cue_args_research_fixture import ROOM, fixture, with_native_argument

VERBS = {"Pull": (420, 562), "Open": (230, 534), "Close": (232, 565)}
FINISH_TEXT = {"seven": (428, 236, 668, 269), "forty-one": (428, 287, 668, 320)}
ROOF = (400, 192)


def execute(output, scummc, *, local):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    original = scumm_toolchain.inject_interaction_sequences
    hits = 0

    def render(source, room_name, *args, **kwargs):
        nonlocal hits
        result = original(source, room_name, *args, **kwargs)
        if room_name == ROOM:
            hits += 1
            (output / "normal.scc").write_text(result, encoding="utf-8")
            if local:
                result = with_native_argument(result)
            (output / "compiled.scc").write_text(result, encoding="utf-8")
        return result

    with patch.object(scumm_toolchain, "inject_interaction_sequences", render):
        archive = export_native_project(raw, scummc, output / "station-cue-args.zip", story_raw=story)
    if not hits:
        raise AssertionError("The normal compiler pipeline never emitted Service")
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(z.read(name))
    (output / "input.studio.json").write_text(canonical_studio_project(story, raw), encoding="utf-8")

    def witness(path, process):
        def frame():
            assert process.poll() is None, "ScummVM stopped"
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def press(name):
            _click(*VERBS[name])
            time.sleep(.15)
            _click(*PANELS["status"][2])
            run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

        def until(label, pred, timeout=8):
            limit = time.monotonic() + timeout
            while time.monotonic() < limit:
                seen = frame()
                value = pred(seen)
                if value:
                    seen.save(path / f"{label}.png")
                    return value
                time.sleep(.045)
            frame().save(path / f"{label}-missing.png")
            raise AssertionError(f"Native event not observed: {label}")

        baseline = frame()
        assert close_rgb(baseline.getpixel(ROOF), (39, 49, 62), 10), baseline.getpixel(ROOF)
        press("Pull")
        pull_at = until("pull-seven-start", lambda f: time.monotonic() if close_rgb(f.getpixel(ROOF), (138, 178, 67), 10) else None)
        press("Open")
        open_at = until("open-global-changed", lambda f: time.monotonic() if close_rgb(f.getpixel(ROOF), (190, 132, 59), 10) else None)
        assert 0 < open_at - pull_at < 3, (pull_at, open_at)
        # Native stored-value messages have no effect before the delayed cue has finished.
        time.sleep(max(0, pull_at + 4.35 - time.monotonic()))

        def text_seen(label, expected):
            before = frame()
            press("Close")
            def predicate(current):
                scores = {key: sum(ImageChops.difference(before.crop(box), current.crop(box))
                                   .convert("L").histogram()[20:]) for key, box in FINISH_TEXT.items()}
                other = next(key for key in FINISH_TEXT if key != expected)
                if scores[other] >= 100 and scores[expected] < 70:
                    current.save(path / f"{label}-unexpected-{other}.png")
                    raise AssertionError(f"Expected {expected}, displayed {other}: {scores}")
                return scores if scores[expected] >= 100 and scores[other] < 70 else None
            return until(label, predicate), before

        first, idle_text = text_seen("first-result", "seven" if local else "forty-one")
        # Check clearing against the same palette, not the room before the source changed.
        until("first-notice-cleared", lambda f: max(sum(ImageChops.difference(
            idle_text.crop(box), f.crop(box)).convert("L").histogram()[20:]) for box in FINISH_TEXT.values()) < 50)
        press("Open")
        time.sleep(4.5)
        second, _ = text_seen("second-result", "forty-one")
        return {"source_switch_s": open_at - pull_at, "first": first, "second": second}

    result = play_station(game, output / "witness", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert result["service_check_passed"]
    return {"local": local, "payload_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                                               for name in ("tentacle.000", "tentacle.001")},
            "observed": result["service_observation"]}


if __name__ == "__main__":
    output, scummc = map(Path, sys.argv[1:])
    report = {"scope": "native research only; no Studio authoring claim",
              "control": execute(output / "live-control", scummc, local=False),
              "candidate": execute(output / "local-value", scummc, local=True)}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
