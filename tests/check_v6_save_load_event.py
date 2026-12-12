"""Author two normal save/load callbacks and observe their native ordering."""

from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, edit_room_cue_action, replace_sequence_step,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from test_native_scripted_checkpoint import LOAD, SAVE

ROOM, TARGET, SLOT = "Service", "StatusPanel", 9
PHASES = (("Vor Speichern oder Laden", "before", "Vor dem Speicherwechsel", 1),
          ("Nach Speichern oder Laden", "after", "Nach dem Speicherwechsel", 10))
VALUE = "var:Speicherfolge"
READ = f"{ROOM}|{TARGET}|LookAt"
MARKERS = ((0, 27, "KEIN SPEICHERWECHSEL"), (11, 51, "BEIDE PHASEN GELAUFEN"),
           (111, 75, "TESTWERT VERAENDERT"), (22, 99, "ZWEITER SPEICHERWECHSEL"))


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for _, _, title, increment in PHASES:
        raw, cue = save_room_cue(raw, ROOM, None, title, scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable ändern",
                                   target_id=VALUE, amount=increment)
    for verb, label in (("Open", SAVE), ("Close", LOAD)):
        raw = append_sequence_step(raw, ROOM, TARGET, verb, label, None, None, None, SLOT)
    raw = append_sequence_step(raw, ROOM, TARGET, "Pull", "Spielvariable ändern", None, None, VALUE, 100)
    _, y, caption = MARKERS[0]
    raw = append_sequence_step(raw, ROOM, TARGET, "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, 120, y, subtitle=caption)
    raw = set_sequence_condition(raw, READ, VALUE, 0)
    for value, y, caption in MARKERS[1:]:
        raw = duplicate_sequence_variant(raw, f"{READ}|{VALUE}|0", VALUE, value)
        raw = replace_sequence_step(raw, f"{READ}|{VALUE}|{value}", 0, "Raummeldung anzeigen",
                                    None, None, None, None, 120, y, "S", caption)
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
                    cue.label: cue.save_load_trigger for cue in parse_document(native).room_cues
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
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_save_load_probe import (
        open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
    )
    from adventure_studio.scumm_station_probe import PANELS, in_room, observation, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        saves = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
        checkpoint, manual = saves / f"tentacle.c{SLOT:02d}", saves / "tentacle.s01"
        assert not checkpoint.exists() and not manual.exists()

        def frame():
            assert process.poll() is None, "Original interpreter stopped"
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def wait(label, condition):
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                image = frame()
                image.save(folder / f"scummvm-{label}.png")
                if result := condition(image):
                    return result
                time.sleep(.075)
            raise AssertionError(f"Native save/load state not observed: {label}")

        def read(label, expected):
            baseline = frame()
            _run(["xdotool", "mousemove", *map(str, PANELS["status"][2]), "sleep", ".2", "click", "3",
                  "sleep", ".25", "mousemove", "10", "10"], timeout=5)

            def notice(image):
                counts = {}
                for value, y, _ in MARKERS:
                    box = (428, 184 + 2*y - 5, 720, 184 + 2*y + 28)
                    glyph = (65, 129, 189)
                    counts[value] = sum(a != glyph and b == glyph for a, b in
                                        zip(baseline.crop(box).getdata(), image.crop(box).getdata()))
                hits = [value for value, count in counts.items() if count >= 75]
                if not hits:
                    return None
                assert hits == [expected], (label, counts)
                return counts

            counts = wait(label, notice)
            time.sleep(2.1)
            return counts

        def act(verb):
            _click(*VERBS[verb])
            time.sleep(.20)
            _click(*PANELS["status"][2])
            _run(["xdotool", "mousemove", "10", "10"], timeout=5)

        traces = [read("before-any-save", 0)]
        act("Open")
        wait("checkpoint-file-created", lambda _: checkpoint.is_file() and checkpoint.stat().st_size)
        checkpoint_hash = sha256(checkpoint.read_bytes()).hexdigest()
        traces.append(read("after-checkpoint-save", 11))
        act("Pull")
        traces.append(read("state-changed-after-save", 111))
        act("Close")
        time.sleep(2)
        traces.append(read("after-checkpoint-load", 11))
        assert not manual.exists()

        open_native_global_menu()
        time.sleep(2)
        menu = folder / "scummvm-manual-save-menu.png"
        frame().save(menu)
        verify_global_menu_ready(menu)
        verify_no_original_menu_behind_gmm(menu)
        _click(512, 367)
        time.sleep(2)
        _click(298, 285)
        time.sleep(2)
        _run(["xdotool", "type", "--clearmodifiers", "Station Speicherfolge"], timeout=12)
        _click(618, 414)
        wait("manual-slot-created", lambda _: manual.is_file() and in_room(observation(folder, "manual-slot-created"), "service"))
        time.sleep(2)
        traces.append(read("after-manual-save", 22))
        assert sha256(checkpoint.read_bytes()).hexdigest() == checkpoint_hash
        return {"counter_sequence": [0, 11, 111, 11, 22], "notice_ink": traces,
                "checkpoint_sha256": checkpoint_hash, "manual_sha256": sha256(manual.read_bytes()).hexdigest()}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "observed", game / "project.json", service_observer=witness, service_check_only=True)
    assert observed["service_check_passed"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "save-load-event.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True, "reference_checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
