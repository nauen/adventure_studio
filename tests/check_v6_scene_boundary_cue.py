"""Author classic scene callbacks and witness both ordinary and Escape paths."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import duplicate_sequence_variant, replace_sequence_step, set_sequence_condition
from scene_boundary_authoring_fixture import INSIDE, ROOM, ROUTINES, TARGET, TOTAL, source

PHASES = (("Beim Beginn einer Zwischenszene", "start", ROUTINES[0][0], 1),
          ("Am Ende einer Zwischenszene", "end", ROUTINES[1][0], 10))
POSITIONS = {"initial": 27, "during": 45, "complete": 73, "inside": 102}


def seed():
    story, raw = source()
    for verb, name, variants in (
        ("LookAt", TOTAL, ((0, "initial", "NOCH KEINE SZENE"), (11, "complete", "SZENE IST BEENDET"))),
        ("Close", INSIDE, ((0, "initial", "KEIN START ERFASST"), (1, "inside", "START IN SZENE ERFASST"))),
    ):
        key = f"{ROOM}|{TARGET}|{verb}"
        raw = set_sequence_condition(raw, key, name, 0)
        raw = duplicate_sequence_variant(raw, f"{key}|{name}|0", name, variants[1][0])
        for value, pos, caption in variants:
            raw = replace_sequence_step(raw, f"{key}|{name}|{value}", 0, "Raummeldung anzeigen",
                                        None, None, None, None, 120, POSITIONS[pos], "S", caption)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved, mobile = [output / file for file in ("source.studio.json", "saved.studio.json", "mobile.studio.json")]
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430 and not native.is_visible():
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                select(page, "native-room", ROOM)
                for label, _, title, _ in PHASES:
                    select(page, "room-cue-select", title)
                    widget = page.locator("#room-cue-trigger")
                    radio = widget.get_by_role("radio", name=label, exact=True)
                    if width == 1440:
                        expect(widget.get_by_role("radio", name="Durch eine Interaktion")).to_be_checked()
                        widget.locator("label").filter(has_text=label).click()
                        expect(radio).to_be_checked()
                        page.locator("#room-cue-save").click()
                        expect(page.locator("#room-cue-status textarea, #room-cue-status input")).to_have_value(
                            "Hintergrundablauf gespeichert.")
                    expect(radio).to_be_checked()
                widget.scroll_into_view_if_needed()
                rect = widget.bounding_box()
                assert rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                widget.screenshot(path=str(output / f"triggers-{width}.png"))
                result = saved if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", result)
                actual_story, native = parse_studio_project(result.read_text())
                assert actual_story == story and {
                    cue.label: cue.scene_boundary_trigger for cue in parse_document(native).room_cues
                } == {title: phase for _, phase, title, _ in PHASES}
                if os.environ.get("CHECK_EDITOR_ONLY") != "1":
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert saved.read_bytes() == mobile.read_bytes()


def native(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _run
    from adventure_studio.scumm_station_probe import PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    def witness(verb, skip):
        def observe(folder, process):
            def frame():
                assert process.poll() is None, "Original interpreter stopped"
                return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

            def notice(label, position, baseline, timeout=16):
                deadline = time.monotonic() + timeout
                y = POSITIONS[position]
                box = (428, 184 + 2*y - 5, 720, 184 + 2*y + 28)
                glyph = (65, 129, 189)
                while time.monotonic() < deadline:
                    current = frame()
                    score = sum(a != glyph and b == glyph for a, b in
                                zip(baseline.crop(box).getdata(), current.crop(box).getdata()))
                    if score >= 75:
                        current.save(folder / f"scummvm-{label}.png")
                        return score
                    time.sleep(.075)
                frame().save(folder / f"scummvm-{label}-missing.png")
                raise AssertionError(f"Native scene caption not observed: {label}")

            def act(action):
                x, y = PANELS["status"][2]
                if action == "LookAt":
                    _run(["xdotool", "mousemove", str(x), str(y), "sleep", ".25", "click", "3",
                          "sleep", ".25", "mousemove", "10", "10"], timeout=5)
                else:
                    vx, vy = VERBS[action]
                    _run(["xdotool", "mousemove", str(vx), str(vy), "sleep", ".25", "click", "1",
                          "sleep", ".22", "mousemove", str(x), str(y), "sleep", ".25", "click", "1",
                          "sleep", ".2", "mousemove", "10", "10"], timeout=5)

            engine_log = folder / "scummvm.log"
            initial_native_ends = engine_log.read_text(errors="replace").count("DEBUG: cutscene end")
            baseline = frame()
            act("LookAt")
            initial = notice("no-scene-yet", "initial", baseline)
            time.sleep(2.4)
            act(verb)
            during = notice("within-scene", "during", baseline)
            began = time.monotonic()
            if skip:
                _run(["xdotool", "key", "Escape"], timeout=5)
                time.sleep(1.7)
            else:
                # The in-scene caption completes before the authored seven
                # seconds begin. Do not send a click while SCUMM still
                # suppresses input; observe the original engine ending.
                deadline = time.monotonic() + 16
                while engine_log.read_text(errors="replace").count("DEBUG: cutscene end") == initial_native_ends:
                    assert process.poll() is None, "Original interpreter stopped before ending the scene"
                    assert time.monotonic() < deadline, "Native cutscene end not observed"
                    time.sleep(.075)
                time.sleep(.35)
            act("LookAt")
            complete = notice("scene-complete", "complete", baseline, timeout=5)
            elapsed = time.monotonic() - began
            if skip:
                assert elapsed < 6.8, elapsed
            time.sleep(2.4)
            act("Close")
            inside = notice("start-value-captured-inside", "inside", baseline)
            time.sleep(2.4)
            act("LookAt")
            repeat = notice("ordinary-actions-do-not-trigger-scene", "complete", baseline)
            return {"verb": verb, "escape": skip, "seconds_from_scene_start_caption": elapsed,
                    "total_before": 0, "captured_inside": 1, "total_after": 11,
                    "ordinary_repeat": 11, "notice_ink": [initial, during, complete, inside, repeat]}
        return observe

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = {}
    for key, verb, escape in (("normal", "Open", False), ("explicit-input-escape", "Pull", True)):
        case = run(game, output / key, game / "project.json", service_observer=witness(verb, escape),
                   service_check_only=True, engine_debug=True)
        assert case["service_check_passed"]
        observed[key] = case["service_observation"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "scene-boundary.json").write_text(json.dumps({
        **observed, "both_endings_passed": True, "reference_checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
