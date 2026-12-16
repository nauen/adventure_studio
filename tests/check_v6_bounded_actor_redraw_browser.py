"""Author bounded actor draw waits in Chrome, then replay the same linked Station 7 package."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import Popen, run
import sys
import time

from PIL import ImageChops, ImageGrab
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ACTOR_ANIM_CADENCE_KIND, WAIT_ACTOR_DRAW_IDLE_KIND, append_sequence_step, replace_sequence_step,
    sequence_steps,
)
from check_v6_actor_redraw_wait import EDGE_ACTOR, EDGE_ID, EDGE_WAIT, ROOM, project
from check_v6_named_native_inspection import extract
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

PANEL = "AlarmPanel"
POINT = (192 + 2 * 232, 184 + 2 * 107)
NOTICE = (388, 277, 829, 336)
SAMPLE = (("LookAt", "DrawFinite", 1), ("Close", "DrawLoop", 0))
TEXT = "DRAW RESULT: "
X, Y = 100, 54
BUDGET = 24


def projects():
    os.environ["CHECK_REDRAW_LOOP"] = "1"
    story, raw, _ = project()
    doc = parse_document(raw)
    costumes = []
    for costume in doc.costumes:
        if costume.name == "ServiceBeaconCostume":
            loop = next(animation for animation in costume.animations if animation.name == "gesture")
            finite = replace(loop, name="finite", index=25,
                             directions=tuple(replace(d, loop=False) for d in loop.directions))
            costume = replace(costume, animations=(*costume.animations, finite))
        costumes.append(costume)
    assert tuple(costumes) != doc.costumes
    raw = canonical_json(replace(doc, costumes=tuple(costumes)))
    for kind, animation, amount in ((ACTOR_ANIM_CADENCE_KIND, None, 1),
                                     ("Actor animieren", "finite", None),
                                     ("Auf Actor warten", None, None)):
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", kind, EDGE_ACTOR, animation, None, amount)
    raw = replace_sequence_step(raw, EDGE_ID, EDGE_WAIT + 1, "Raummeldung anzeigen",
                                "var:DrawLoop", "", None, None, X, Y, subtitle=TEXT)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                               "var:DrawFinite", "", None, None, X, Y, subtitle=TEXT)
    for verb, value in (("Open", 1), ("Pull", 0)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Figur anhalten", EDGE_ACTOR, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   None, None, None, None, X, Y, subtitle=TEXT + str(value))
    expected = raw
    for verb, result, _ in SAMPLE:
        expected = replace_sequence_step(expected, f"{ROOM}|{PANEL}|{verb}", EDGE_WAIT,
                                         WAIT_ACTOR_DRAW_IDLE_KIND, EDGE_ACTOR, None, "var:" + result, BUDGET)
    return story, raw, expected


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = projects()
    seed = output / "seed.studio.json"
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width in (1440, 430):
            saved = output / f"game-{width}.studio.json"
            for reopened in (False, True):
                page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                try:
                    open_project(page, saved if reopened else seed, width == 430)
                    select(page, "native-hotspot", PANEL)
                    for verb, result, _ in SAMPLE:
                        identity = f"{ROOM}|{PANEL}|{verb}"
                        label = f"{ROOM} / {PANEL} / {verb}"
                        select(page, "native-condition-sequence", label + " [sonst/immer]")
                        loaded = page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                        expect(loaded).to_have_value(f"{label} / Schritt 1")
                        steps = sequence_steps(expected if reopened else raw, identity)
                        select(page, "native-action-step-pick", f"{EDGE_WAIT+1}. {steps[EDGE_WAIT]}")
                        expect(loaded).to_have_value(f"{label} / Schritt {EDGE_WAIT+1}")
                        actor = page.locator("#native-action-actor [role=combobox]")
                        target = page.locator("#native-action-target [role=combobox]")
                        limit = page.locator("#native-action-amount input")
                        if not reopened:
                            choose_action(page, WAIT_ACTOR_DRAW_IDLE_KIND)
                            expect(actor).to_be_visible()
                            select(page, "native-action-actor", EDGE_ACTOR)
                            select(page, "native-action-target", result)
                            limit.fill(str(BUDGET))
                            page.locator("#native-action-replace").click()
                            label = sequence_steps(expected, identity)[EDGE_WAIT]
                            expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(label)))
                        expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(WAIT_ACTOR_DRAW_IDLE_KIND)
                        expect(actor).to_have_value(EDGE_ACTOR)
                        expect(target).to_have_value(result)
                        expect(limit).to_have_value(str(BUDGET))
                        print(f"{width}px {'reopen' if reopened else 'edit'}: {verb}", flush=True)
                    if not reopened:
                        download(page, "studio-project-save", "studio-project-download", saved)
                        got_story, got_raw = parse_studio_project(saved.read_text())
                        assert got_story == story and parse_document(got_raw) == parse_document(expected)
                    else:
                        download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
                except Exception:
                    page.screenshot(path=str(output / f"chrome-{width}-{reopened}-failure.png"), timeout=10000)
                    (output / f"chrome-{width}-{reopened}-aria.txt").write_text(page.locator("body").aria_snapshot())
                    raise
                finally:
                    page.context.close()
        app.close()
    for extension in ("studio.json", "zip"):
        assert (output / f"game-1440.{extension}").read_bytes() == (output / f"game-430.{extension}").read_bytes()


def observe(output, process):
    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    equal = lambda a, b: ImageChops.difference(a, b).getbbox() is None

    def observe_verb(verb, label, watching=0):
        before = frame()
        baseline = before.crop(NOTICE)
        vx, vy = VERBS[verb]
        run(["xdotool", "mousemove", str(vx), str(vy), "sleep", ".12", "mousedown", "1",
             "sleep", ".09", "mouseup", "1", "sleep", ".12"], check=True, timeout=5)
        x, y = PANELS["alarm"][2]
        run(["xdotool", "mousemove", str(x), str(y)], check=True, timeout=5)
        t0 = time.monotonic()
        # Start capture before the object click is delivered. A synchronous
        # xdotool click can consume several v6 updates before the first sample.
        trigger = Popen(["xdotool", "sleep", ".09", "mousedown", "1", "sleep", ".09",
                         "mouseup", "1", "mousemove", "10", "10"])
        trail, report, view = [(0.0, before.getpixel(POINT))], None, None
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            candidate = frame()
            now = round(time.monotonic() - t0, 3)
            color = candidate.getpixel(POINT)
            if trail[-1][1] != color:
                trail.append((now, color))
                if len(trail) < 10:
                    candidate.save(output / f"{label}-pose-{len(trail):02d}.png")
            visible = sum(ImageChops.difference(candidate.crop(NOTICE), baseline).convert("L").histogram()[35:])
            if report is None and visible >= 100:
                report, view = now, candidate.crop(NOTICE)
                candidate.save(output / f"{label}-result.png")
            if report is not None and now - report >= watching:
                break
            time.sleep(.008)
        assert trigger.wait(timeout=5) == 0
        if report is None:
            frame().save(output / f"{label}-missing.png")
            before.save(output / f"{label}-before.png")
            raise AssertionError(f"No following result for {label}; observed poses {trail}")
        end = time.monotonic() + 10
        while time.monotonic() < end:
            if equal(frame().crop(NOTICE), baseline):
                # Let the v6 sentence tick return to neutral after glyphs clear.
                time.sleep(.16)
                return report, trail, view
            time.sleep(.06)
        raise AssertionError(f"Result did not clear: {label}")

    refs = {value: observe_verb(verb, f"literal-{value}")[2] for verb, value in (("Open", 1), ("Pull", 0))}
    assert not equal(refs[0], refs[1]), "The two literal references must differ"
    results = {}
    for trial in (1, 2):
        for verb, name, value in SAMPLE:
            elapsed, trail, observed = observe_verb(verb, f"{name}-{trial}", watching=.65)
            assert equal(refs[value], observed) and not equal(refs[1-value], observed), (name, value, trail)
            earned = {color for _, color in trail}
            expected_poses = {(246, 226, 49), (230, 97, 106), (164, 52, 246)}
            assert expected_poses.issubset(earned), (name, trail)
            print(f"{name}-{trial} shows {value}: {elapsed:.3f}s / {len(trail)-1} sampled pose changes", flush=True)
            if value:
                assert elapsed >= trail[-1][0] - .045, (elapsed, trail)
            else:
                assert any(t > elapsed + .1 for t, _ in trail), (elapsed, trail)
            results[f"{name}-{trial}"] = {"visible_value": value, "seconds": elapsed, "pose_trace": trail}
            observe_verb("Open", f"reset-{name}-{trial}")
    return results


def native(output):
    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    game = extract(archive, output / "linked")
    observed = station(game, output / "draw-status", game / "project.json",
                       service_check_only=True, service_observer=observe)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "draw-status.json").write_text(json.dumps({
        "passed": True, "measurements": observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    (native if "--native" in sys.argv else browser)(output)
