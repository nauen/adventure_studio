"""Set two ordinary call inputs, then play the exact Desktop and phone export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, ROOM_CUE_START, append_sequence_step, edit_room_cue_action,
    save_room_cue, sequence_choices, sequence_steps, set_cue_start_input, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, TITLE = "Service", "StatusPanel", "Prüfablauf"
CASES = {"Open": (7, "#8ab243"), "Pull": (24, "#be843b"), "Close": (41, "#388bbd")}
NATIVE_FILES = ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json")


def identity(verb):
    return f"{ROOM}|{PANEL}|{verb}"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, TITLE)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=2)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                              source="var:ProbeInput", target_id="var:ProbeResult")
    def append(raw, verb, kind, target=None, amount=None, subtitle=None):
        return append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None, target, amount,
                                    subtitle=subtitle)
    starts = {}
    for verb in CASES:
        raw = append(raw, verb, "Spielvariable setzen", "var:ProbeInput", 41)
        if verb == "Pull":
            raw = append(raw, verb, "Spielvariable setzen", "var:OtherValue", 24)
        raw = append(raw, verb, ROOM_CUE_START, cue)
        starts[verb] = len(sequence_steps(raw, identity(verb))) - 1
        if verb == "Pull":
            raw = append(raw, verb, "Spielvariable setzen", "var:OtherValue", 63)
    for result, color in CASES.values():
        raw = append(raw, "LookAt", "Raumfarbe setzen", amount=9, subtitle=color)
        raw = set_sequence_condition(raw, identity("LookAt"), "var:ProbeResult", result,
                                     second_target="var:ProbeInput", second_value=41)
    return story, raw, starts


def linked_hashes(path):
    with ZipFile(path) as archive:
        return {name: sha256(archive.read(name)).hexdigest() for name in NATIVE_FILES}


def author(output):
    from playwright.sync_api import expect, sync_playwright
    output.mkdir(parents=True, exist_ok=True)
    story, raw, starts = fixture()
    original = output / "original.studio.json"
    original.write_text(canonical_studio_project(story, raw))
    saved = output / "saved.studio.json"
    desktop, mobile = output / "desktop.zip", output / "mobile.zip"
    captions = {key: title for title, key in sequence_choices(raw)}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def choose(id, label):
            scope = page.locator("#" + id)
            box = scope.get_by_role("combobox")
            expect(box).to_be_visible(timeout=60000)
            if box.input_value() != label:
                box.click()
                scope.get_by_role("option", name=label, exact=True).click()
            expect(box).to_have_value(label, timeout=60000)

        def field(id):
            return page.locator(f"#{id} :is(input,textarea)").first

        def load(path, width):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 840}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            title = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=title, exact=True)
            overflow = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(overflow).first).to_be_visible()
            if tab.is_visible():
                tab.click()
            else:
                overflow.click()
                page.get_by_role("button", name=title, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")
            choose("native-room", ROOM)

        def step(verb):
            choose("native-condition-sequence", captions[identity(verb)])
            # First step is a variable set; selecting it must never show start inputs.
            expect(page.locator("#native-cue-start-values:visible")).to_have_count(0, timeout=10000)
            choose("native-action-step-pick", f"{starts[verb] + 1}. Hintergrundablauf starten: {TITLE}")
            expect(field("native-cue-start-input")).to_have_value("ProbeInput")

        def download(button, holder, path):
            page.locator("#" + button).click()
            link = page.locator(f"#{holder} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(original, 1440)
            step("Open")
            choose("native-cue-start-source", "Feste Zahl")
            field("native-cue-start-number").fill("7")
            page.locator("#native-cue-start-save").click()
            expect(field("native-project-report")).to_have_value("Startwert gespeichert: ProbeInput ← 7")
            step("Pull")
            choose("native-cue-start-source", "Spielwert: OtherValue")
            page.locator("#native-cue-start-save").click()
            expect(field("native-project-report")).to_have_value("Startwert gespeichert: ProbeInput ← OtherValue")
            download("studio-project-save", "studio-project-download", saved)
            actual_story, actual = parse_studio_project(saved.read_text())
            expected = set_cue_start_input(raw, identity("Open"), starts["Open"], "ProbeInput", "number", 7)
            expected = set_cue_start_input(expected, identity("Pull"), starts["Pull"], "ProbeInput", "var:OtherValue", None)
            assert actual_story == story and parse_document(actual) == parse_document(expected)
            download("native-game-export-button", "native-game-export-file", desktop)
            load(saved, 430)
            for verb, source in (("Open", "Feste Zahl"), ("Pull", "Spielwert: OtherValue"),
                                 ("Close", "Standardwert der Eingabe")):
                step(verb)
                expect(field("native-cue-start-source")).to_have_value(source)
                if verb == "Open":
                    expect(field("native-cue-start-number")).to_have_value("7")
            download("native-game-export-button", "native-game-export-file", mobile)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    linked = linked_hashes(desktop)
    assert linked_hashes(mobile) == linked
    (output / "browser-proof.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "desktop_sha256": sha256(desktop.read_bytes()).hexdigest(),
        "mobile_sha256": sha256(mobile.read_bytes()).hexdigest(), "linked_sha256": linked,
    }, indent=2) + "\n")


def native(output):
    import os
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
    from replay_station_cue_capture import ROOF, VERBS

    proof = json.loads((output / "browser-proof.json").read_text())
    assert proof["passed"] and proof["mobile_fresh_reopen"]
    for path in (output / "desktop.zip", output / "mobile.zip"):
        assert linked_hashes(path) == proof["linked_sha256"]
        assert sha256(path.read_bytes()).hexdigest() == proof[path.stem + "_sha256"]
    assert sha256((output / "saved.studio.json").read_bytes()).hexdigest() == proof["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(output / "desktop.zip") as archive:
        for name in NATIVE_FILES:
            (game / name).write_bytes(archive.read(name))

    def observe(folder, process):
        def press(name):
            _click(*VERBS[name])
            time.sleep(.15)
            _click(*PANELS["status"][2])

        # From the room entrance the actor must first reach the distant
        # panel; an immediate second command would cancel that queued walk.
        _click(*PANELS["status"][2])
        time.sleep(4)
        result = {}
        for verb, (value, color) in CASES.items():
            press(verb)
            time.sleep(3.6)
            press("LookAt")
            expected = bytes.fromhex(color[1:])
            limit = time.monotonic() + 5
            while time.monotonic() < limit and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                rgb = frame.getpixel(ROOF)
                if close_rgb(rgb, expected, 10):
                    frame.save(folder / (verb + ".png"))
                    result[verb] = {"value": value, "uncorrupted_default": 41, "rgb": rgb}
                    break
                time.sleep(.05)
            else:
                if process.poll() is None:
                    frame.save(folder / (verb + "-missing.png"))
                raise AssertionError(f"{verb} did not expose value {value} without overwriting ProbeInput")
        return result

    seen = play_station(game, output / "native-calls", game / "project.json",
                        service_check_only=True, service_observer=observe)
    assert seen["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-proof.json").write_text(json.dumps({
        **proof, "values": seen["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
