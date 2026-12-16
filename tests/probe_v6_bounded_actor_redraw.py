"""Disambiguate the v6 redraw flag from a frame advance, using unchanged ScummVM."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time

from PIL import ImageChops, ImageGrab
from adventure_studio import scumm_toolchain
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import ACTOR_ANIM_CADENCE_KIND, replace_sequence_step
from check_v6_actor_redraw_wait import EDGE_ACTOR, EDGE_ID, project
from check_v6_named_native_inspection import extract
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

POINT = (192 + 2 * 232, 184 + 2 * 107)
NOTICE = (388, 277, 829, 336)
MARKERS = {"stable": (192 + 2 * 252, 184 + 2 * 92), "deadline": (192 + 2 * 267, 184 + 2 * 92)}


def observer(output, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    before = frame()
    before.save(output / "untriggered.png")
    click(VERBS["Close"])
    click(PANELS["alarm"][2])
    run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
    trail, notice_t, marks = [], None, {}
    t0 = time.monotonic()
    while time.monotonic() - t0 < 5.5:
        now = round(time.monotonic() - t0, 3)
        view = frame()
        color = view.getpixel(POINT)
        if not trail or trail[-1][1] != color:
            trail.append((now, color))
            if len(trail) < 12:
                view.save(output / f"pose-{len(trail):02d}.png")
        count = sum(ImageChops.difference(view.crop(NOTICE), before.crop(NOTICE)).convert("L").histogram()[35:])
        if count >= 100 and notice_t is None:
            notice_t = now
            view.save(output / "following-notice.png")
        for name, pos in MARKERS.items():
            if name not in marks and view.getpixel(pos) != before.getpixel(pos):
                marks[name] = now
                view.save(output / f"{name}-marker.png")
        time.sleep(.025)
    return {"pose_changes": len(trail) - 1, "pose_trace": trail[:12], "first_notice_seconds": notice_t, "branches": marks}


def witness(output, upstream):
    os.environ["CHECK_REDRAW_LOOP"] = "1"
    story, _, fixture = project()
    control = parse_document(fixture)
    generate = scumm_toolchain.inject_interaction_sequences
    edits = 0

    def raw_wait(src, room, *args, **kwargs):
        nonlocal edits
        rendered = generate(src, room, *args, **kwargs)
        if room == "Service":
            guard = rf"(getActorRoom\({EDGE_ACTOR}\) == VAR_ROOM && getActorCostume\({EDGE_ACTOR}\) != 0\) \{{\s*)breakScript\(\);"
            probe = "ASProbeRedrawWait"
            lead = re.search(r"(?m)^    object [A-Za-z0-9_]+ \{", rendered)
            assert lead, room
            rendered = (rendered[:lead.start()] + f"    local script {probe}() {{\n"
                        + f"        waitForAnimation({EDGE_ACTOR});\n    }}\n" + rendered[lead.start():])
            command = (
                f"{probe}();\n"
                + (f"                if (isScriptRunning({probe})) breakScript();\n" * 24)
                + f"                if (isScriptRunning({probe})) {{\n"
                + f"                    stopScript({probe});\n"
                + "                    drawBox(265,90,269,94,7);\n"
                + "                } else drawBox(250,90,254,94,7);\n"
            )
            rendered, count = re.subn(guard, lambda match: match.group(1) + command, rendered)
            assert count == 1, (room, count)
            edits += count
        return rendered

    results = {}
    for case in ("next-draw-loop", "bounded-loop", "bounded-finite"):
        scumm_toolchain.inject_interaction_sequences = generate if case == "next-draw-loop" else raw_wait
        raw = fixture
        if case == "bounded-finite":
            costumes = tuple(
                replace(costume, animations=tuple(
                    replace(animation, directions=tuple(replace(d, loop=False) for d in animation.directions))
                    if animation.name == "gesture" else animation for animation in costume.animations
                )) if costume.name == "ServiceBeaconCostume" else costume for costume in control.costumes
            )
            assert costumes != control.costumes
            raw = canonical_json(replace(control, costumes=costumes))
        archive = output / f"{case}.zip"
        export_native_project(raw, upstream, archive, story_raw=story)
        game = extract(archive, output / f"{case}-linked")
        report = station(game, output / f"{case}-scummvm", game / "project.json",
                         service_check_only=True, service_observer=observer)
        assert report["service_check_passed"]
        results[case] = {**report["service_observation"], "zip_sha256": sha256(archive.read_bytes()).hexdigest()}
        print(case, json.dumps(results[case]), flush=True)
    assert edits == 2, edits
    # Validity checks only: do not infer a runtime restriction from a fixture that never animates.
    assert results["next-draw-loop"]["first_notice_seconds"] is not None
    assert results["next-draw-loop"]["pose_changes"] >= 2
    for case, branch in (("bounded-loop", "deadline"), ("bounded-finite", "stable")):
        actual = results[case]
        assert actual["pose_changes"] >= 2 and actual["first_notice_seconds"] is not None, actual
        assert set(actual["branches"]) == {branch}, actual
    finite = results["bounded-finite"]
    # Sample cadence may catch the final draw alongside the branch marker, never a full frame before it.
    assert finite["branches"]["stable"] >= finite["pose_trace"][-1][0] - .045, finite
    (output / "native-wait-matrix.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.mkdir(parents=True, exist_ok=True)
    witness(path, Path(sys.argv[2]))
