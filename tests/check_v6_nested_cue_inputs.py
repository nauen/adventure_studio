"""Normal Studio authoring and native start/wait/stop composition in Station 7."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.scumm_project import RoomCueStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, ROOM_CUE_WAIT, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from check_v6_named_native_inspection import extract
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select

ROOM, PANEL = "Service", "StatusPanel"
SUPERVISOR, WORKER, CANCEL = "Prüfung koordinieren", "Messung durchführen", "Prüfung abbrechen"
ACTIONS = ((SUPERVISOR, ROOM_CUE_START, None), (SUPERVISOR, ROOM_CUE_WAIT, 6), (CANCEL, ROOM_CUE_STOP, None))


def seed(output):
    (output / "fixture").mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), output / "fixture"))
    raw, main = save_room_cue(raw, ROOM, None, SUPERVISOR)
    raw, worker = save_room_cue(raw, ROOM, None, WORKER)
    raw, cancel = save_room_cue(raw, ROOM, None, CANCEL)
    raw = edit_room_cue_action(raw, ROOM, worker, "steps", "append", kind="Warten", amount=3)
    raw = edit_room_cue_action(raw, ROOM, worker, "steps", "append", kind="Spielwert vom Ablaufstart übernehmen",
                               target_id="var:ProbeResult", source="var:ProbeInput")
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen", None, None, "var:ProbeResult", 7)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Raumfarbe setzen", None, None, None, 9, subtitle="#8ab243")
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", ROOM_CUE_START, None, None, main, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_CUE_START, None, None, cancel, None)
    for result, text, y in ((7, "CAPTURED SEVEN", 28), (41, "CAPTURED FORTY ONE", 54)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raummeldung anzeigen",
                                   None, None, None, None, 120, y, subtitle=text)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", "var:ProbeResult", result)
    raw = edit_room_cue_action(raw, ROOM, main, "steps", "append", kind="Temporären Ablaufwert setzen",
                               target_id="Prüfwert", amount=41)
    return story, raw


def verify_project(path):
    _, raw = parse_studio_project(path.read_text())
    cues = {cue.label: cue for cue in parse_document(raw).room_cues if cue.room == ROOM}
    target = cues[WORKER].id
    assert cues[SUPERVISOR].steps[1:3] == (RoomCueStep(target, "start", argument_bindings=(("ProbeInput", "local:Prüfwert"),)), RoomCueStep(target, "wait", 6))
    assert cues[SUPERVISOR].steps[3].index == 9
    assert cues[CANCEL].steps == (RoomCueStep(target, "stop"),)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed(output)
    initial, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "phone.studio.json"))
    initial.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, stored in ((1440, initial, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def field(id):
                return page.locator(f"#{id} :is(input,textarea)").first

            def action(kind):
                box = page.locator("#room-cue-action [role=combobox]")
                if box.input_value() != kind:
                    box.click()
                    box.press("ControlOrMeta+a")
                    box.press("Backspace")
                    box.press_sequentially(kind)
                    page.locator("#room-cue-action").get_by_role("option", name=kind, exact=True).click()
                expect(box).to_have_value(kind)

            def add(count):
                page.locator("#room-cue-add").click()
                expect(field("room-cue-status")).to_have_value(
                    f"Aktionen gespeichert: {count} {'Schritt' if count == 1 else 'Schritte'}.")

            try:
                open_project(page, source, width == 430)
                select(page, "native-room", ROOM)
                if width == 1440:
                    for cue, kind, seconds in ACTIONS:
                        select(page, "room-cue-select", cue)
                        action(kind)
                        # Wait for the new action form, not the previous target still in the DOM.
                        if seconds:
                            deadline = page.get_by_role("spinbutton", name="Höchstens Sekunden warten")
                            expect(deadline).to_be_visible()
                            deadline.fill(str(seconds))
                            expect(deadline).to_have_value(str(seconds))
                        target = page.get_by_role("combobox", name="Zielablauf")
                        expect(target).to_be_visible()
                        select(page, "room-cue-target", WORKER)
                        expect(target).to_have_value(WORKER)
                        add(3 if seconds else 2 if cue == SUPERVISOR else 1)
                    select(page, "room-cue-select", SUPERVISOR)
                    select(page, "room-cue-step", f"2. {ROOM_CUE_START}: {WORKER}")
                    receiver = page.get_by_role("combobox", name="Eingabe des Zielablaufs", exact=True)
                    expect(receiver).to_be_visible()
                    expect(receiver).to_have_value("ProbeInput")
                    select(page, "room-cue-call-source", "Temporärer Wert: Prüfwert")
                    page.locator("#room-cue-call-save").click()
                    expect(field("room-cue-status")).to_have_value("Startwert für diesen Aufruf gespeichert.")
                    action("Raumfarbe setzen")
                    field("room-cue-value").fill("9")
                    field("room-cue-color").fill("#f0d23d")
                    add(4)
                else:
                    select(page, "room-cue-select", SUPERVISOR)
                    select(page, "room-cue-step", f"3. {ROOM_CUE_WAIT}: {WORKER} · höchstens 6 s")
                    expect(field("room-cue-value")).to_have_value("6")
                    expect(page.locator("#room-cue-target [role=combobox]")).to_have_value(WORKER)
                download(page, "studio-project-save", "studio-project-download", stored)
                verify_project(stored)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        app.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


def observe(output, process):
    import os
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_cue_capture import FINISH_TEXT, ROOF, VERBS

    def frame():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def press(name):
        _click(*VERBS[name])
        time.sleep(.15)
        _click(*PANELS["status"][2])

    def until(name, pred, timeout=9):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            image = frame()
            if pred(image):
                image.save(output / f"{name}.png")
                return time.monotonic()
            time.sleep(.05)
        frame().save(output / f"missing-{name}.png")
        raise AssertionError(name)

    def verify_text(expected):
        before = frame()
        press("Close")
        region = FINISH_TEXT[expected]
        until(expected, lambda image: sum(ImageChops.difference(
            before.crop(region), image.crop(region)).convert("L").histogram()[20:]) >= 100)
        until(expected + "-gone", lambda image: sum(ImageChops.difference(
            before.crop(region), image.crop(region)).convert("L").histogram()[20:]) < 50)

    def roof(label, color):
        return until(label, lambda image: close_rgb(image.getpixel(ROOF), color, 10))

    press("Pull")
    started = roof("normal-started", (138, 178, 67))
    completed = roof("normal-completed", (240, 210, 61))
    assert 2.4 < completed - started < 6
    verify_text("forty-one")
    press("Pull")
    restarted = roof("second-started", (138, 178, 67))
    time.sleep(.4)
    press("LookAt")
    cancelled = roof("parent-resumed-after-stop", (240, 210, 61))
    assert cancelled - restarted < 2.4
    time.sleep(3.2)
    verify_text("seven")
    return {"waited_for_worker_seconds": completed - started, "resumed_after_stop_seconds": cancelled - restarted,
            "stopped_worker_never_overwrote_result": True, "caller_local_visible_in_target": 41}


def native(output):
    from adventure_studio.scumm_station_probe import run
    package = output / "430.zip"
    assert (output / "1440.zip").read_bytes() == package.read_bytes()
    game = extract(package, output / "linked")
    observed = run(game, output / "composition", game / "project.json", service_check_only=True,
                   engine_debug=True, service_observer=observe)
    assert observed["service_check_passed"]
    endings = run(game, output / "endings", game / "project.json")
    assert endings["passed"] and endings["native_both_endings_same_visible_consequence"]
    assert endings["native_checkpoint_unchanged"]
    (output / "cue-composition.json").write_text(json.dumps({
        **observed["service_observation"], "byte_equal_desktop_phone": True, "both_endings_passed": True,
        "checkpoint_unchanged": True, "export_sha256": sha256(package.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    (browser if sys.argv[1] == "browser" else native)(Path(sys.argv[2]))
