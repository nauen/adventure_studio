"""One real native diagnostic point, two named state readings, and a clean original game."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_native_inspection import NativeInspectionPoint, inspection_value_pairs
from adventure_studio.studio_project import canonical_studio_project
from station_actor_local_value_scenario import CLEAR_VALUE, PANEL, READBACK, ROOM, seed

VALUE = READBACK[0][2]
LINKED = "project.json", "tentacle.000", "tentacle.001", "game-goal.json", "story.json"


def extract(archive, dest):
    dest.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for name in LINKED:
            (dest / name).write_bytes(z.read(name))
    return dest


def native(normal, diagnostic, output, *, value=VALUE, readings=(0, CLEAR_VALUE),
           frame_area=(380, 240, 680, 460), run_control=True, extra_readings=(),
           target_verb="Close", warmup_verb="Open", warmup_seconds=4,
           target_point=None, reset_walk=None, pause_color=None,
           warmup_point=None, warmup_checkpoint=None, native_boot_param=None, pause="after"):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, run as play_station
    from replay_station_cue_capture import VERBS

    test_game = extract(diagnostic, output / "test")
    normal_game = extract(normal, output / "normal")
    assert (test_game / "project.json").read_bytes() == (normal_game / "project.json").read_bytes()
    decode = bytes(n ^ 0x69 for n in range(256))
    test_data = (test_game / "tentacle.001").read_bytes().translate(decode)
    normal_data = (normal_game / "tentacle.001").read_bytes().translate(decode)
    markers = tuple(m.decode() for m in re.findall(rb"AS-DIAG ([a-z0-9]{12}) before", test_data))
    assert b"AS-DIAG " not in normal_data
    values = (value, *(name for name, _ in extra_readings))
    points = tuple(NativeInspectionPoint(f"{ROOM}|{PANEL}|{target_verb}", name, marker)
                   for name, marker in zip(values, markers, strict=True))
    marker = markers[-1]

    def verify(trace):
        if not extra_readings:
            assert inspection_value_pairs(trace, points[0]) == (readings,)
        else:
            from adventure_studio.scumm_inspection_watches import NativeInspectionWatches, inspection_watch_groups
            expected = ((value, *readings), *((name, *pair) for name, pair in extra_readings))
            observed = inspection_watch_groups(trace, NativeInspectionWatches(points))
            assert observed == (expected,), (observed, expected)

    def witness(folder, process):
        path = folder / "scummvm.log"

        def clicks(verb, point=None):
            x, y = point or PANELS["status"][2]
            run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
                 "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                 "sleep", ".20", "mousemove", "10", "10"], check=True, timeout=5)

        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(frame_area)

        def delta(old, new):
            return sum(ImageChops.difference(old, new).convert("L").histogram()[35:])

        def signal(current):
            if pause_color is None:
                return None
            return sum(color == pause_color for color in current.getdata())

        if warmup_verb is not None:
            clicks(warmup_verb, warmup_point)
            time.sleep(warmup_seconds)
            if reset_walk is not None:
                from adventure_studio.scumm_station_probe import _walk_click
                _walk_click(*reset_walk)
                run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
                time.sleep(2)
        log = path.read_text(errors="replace")
        if warmup_checkpoint is not None:
            assert f"DEBUG: {warmup_checkpoint}" in log, "The preceding authored interaction did not run"
        assert not any(f"AS-DIAG {m}" in log for m in markers)
        baseline = frame()
        baseline.save(folder / "named-inspection-before.png")
        if pause_color is not None:
            assert signal(baseline) < 70, "The test-point message was unexpectedly visible before the action"
        clicks(target_verb, target_point)
        limit = time.monotonic() + 10
        paused = False
        peak = 0
        while time.monotonic() < limit:
            trace = path.read_text(errors="replace").splitlines()
            shown = frame()
            changed = signal(shown) if pause_color is not None else delta(baseline, shown)
            if changed > peak:
                peak = changed
                shown.save(folder / "named-inspection-peak.png")
            if any(f"AS-DIAG {marker} {pause} " in line for line in trace) and changed >= 300:
                if pause == "after":
                    verify(trace)
                else:
                    assert not any(f"AS-DIAG {m} after " in line for line in trace for m in markers)
                shown.save(folder / "named-inspection-pause.png")
                paused = True
                break
            time.sleep(.1)
        if not paused:
            ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(folder / "named-inspection-timeout.png")
            markers_seen = [line for line in trace if "AS-DIAG" in line]
            raise AssertionError(f"No native point and visible modal pause: peak={peak}, markers={markers_seen}")
        time.sleep(.7)
        still = frame()
        visible = signal(still) if pause_color is not None else delta(baseline, still)
        assert visible >= 300, "The apparent pause disappeared before continuation"
        if pause == "before":
            trace = path.read_text(errors="replace").splitlines()
            assert not any(f"AS-DIAG {m} after " in line for line in trace for m in markers)
        run(["xdotool", "key", "Return"], check=True, timeout=5)
        limit = time.monotonic() + 8
        while time.monotonic() < limit:
            resumed = frame()
            visible = signal(resumed) if pause_color is not None else delta(baseline, resumed)
            final_trace = path.read_text(errors="replace").splitlines()
            if visible < 70 and any(f"AS-DIAG {marker} after " in line for line in final_trace):
                verify(final_trace)
                resumed.save(folder / "named-inspection-continued.png")
                return dict(ignored_other_interaction=True, resumed=True, measurement=list(readings),
                            **({"paused_before_mutation": True} if pause == "before" else {}))
            time.sleep(.1)
        raise AssertionError("The original VM did not resume after the test point")

    p = play_station(test_game, output / "diagnostic", test_game / "project.json",
                     service_observer=witness, service_check_only=True, engine_debug=True,
                     native_boot_param=native_boot_param)
    assert p["service_check_passed"]
    control = {}
    if run_control:
        ends = play_station(normal_game, output / "both-endings", normal_game / "project.json")
        assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
        control = {"both_endings_passed": True, "checkpoint_unchanged": True}
    (output / "native-inspection.json").write_text(json.dumps({
        **p["service_observation"], **control, "marker": marker,
        **({"group_readings": {value: readings, **dict(extra_readings)}, "markers": markers}
           if extra_readings else {}),
        "normal_archive": sha256(normal.read_bytes()).hexdigest(),
        "diagnostic_archive": sha256(diagnostic.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
    return output / "diagnostic" / "scummvm.log"


def studio(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, normal, mobile, diagnostic = (output / name for name in
        ("seed.studio.json", "normal.zip", "normal-mobile.zip", "diagnostic.zip"))
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        phone = app.new_page(viewport={"width": 430, "height": 900}, accept_downloads=True)
        page = app.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        for tab in (phone, page):
            tab.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                tab.route(f"https://{host}/**", lambda route: route.abort())
        try:
            open_project(phone, source, True)
            download_game(phone, mobile)
            open_project(page, source, False)
            download_game(page, normal)
            assert normal.read_bytes() == mobile.read_bytes()
            select(page, "native-hotspot", PANEL)
            select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
            select(page, "native-inspection-value", VALUE)
            download(page, "native-inspection-build", "native-inspection-file", diagnostic)
            log = native(normal, diagnostic, output)
            upload = page.locator("#native-inspection-log input[type=file]")
            upload.set_input_files(str(log))
            expect(page.locator("#native-inspection-result textarea")).to_have_value(
                f"{VALUE}: vorher 0, nachher {CLEAR_VALUE}")
        except Exception:
            page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            raise
        finally:
            app.close()


if __name__ == "__main__":
    studio(Path(sys.argv[1]))
