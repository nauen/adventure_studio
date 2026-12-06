"""Author native marker waits in the normal Station 7 Studio form."""
from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_steps
from station_animation_marker_fixture import ACTOR, color_hex
from station_wait_animation_marker_fixture import CASES, WAIT, expected_project, input_project


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    source.write_text(input_project(), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    expected = parse_document(expected_project(initial_native))
    saved = output / "station-marker-waits.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def ui(selector, target=None, value=None, click=False):
            args = [selector, target, value, click]
            end = time.monotonic() + 40
            while time.monotonic() < end:
                state = page.evaluate("""([selector,label,value,click]) => {
                    const e = [...document.querySelectorAll(selector)].find(e =>
                        e.getClientRects().length && getComputedStyle(e).visibility === 'visible' &&
                        (label === null || (e.getAttribute('aria-label') ||
                        [...(e.labels || [])].map(l => l.textContent).join(' ') ||
                        e.textContent).trim() === label));
                    if (!e) return {ok:false};
                    const current = e.getAttribute('aria-selected') ??
                        (e.type === 'checkbox' ? String(e.checked) : e.value);
                    if (!click) return {ok:value === null || current === value,current};
                    e.scrollIntoView({block:'center'});
                    const r=e.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2;
                    return {ok:!e.disabled && e.contains(document.elementFromPoint(x,y)),x,y};
                }""", args)
                if state["ok"]:
                    if click:
                        page.mouse.click(state["x"], state["y"])
                    return state
                time.sleep(.075)
            raise AssertionError(f"{selector} target={target!r} expect={value!r} click={click}: {state}")

        def field(id):
            return f"#{id} textarea, #{id} input"

        def choose(id, label):
            print(f"{id}: {label}", flush=True)
            box = f"#{id} [role=combobox]"
            if ui(box)["current"] != label:
                ui(box, click=True)
                ui(f"#{id} [role=option]", label, click=True)
            ui(box, value=label)

        def enter(id, label, value):
            box = field(id)
            expect(page.locator(box).first).to_have_accessible_name(re.compile(re.escape(label)))
            ui(box, click=True)
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.keyboard.insert_text(str(value))
            page.keyboard.press("Tab")
            ui(box, value=str(value))

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            ui(field("story-change-report"), value="Gemeinsames Studio-Projekt geladen")
            ui("[role=tab]", "Native Interaktionsabläufe", click=True)
            ui("[role=tab]", "Native Interaktionsabläufe", value="true")
            expect(page.locator(field("native-project-report")).first).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            choose("native-room", "Service")

        def download(button, wrapper, file):
            ui(f"#{button}", click=True)
            selector = f"#{wrapper} a[download]"
            expect(page.locator(selector).first).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                ui(selector, click=True)
            downloaded.value.save_as(str(file))

        def identity(verb):
            return f"Service / StatusPanel / {verb}"

        def select(verb):
            choose("native-condition-sequence", identity(verb) + " [sonst/immer]")
            # Editing a step needs the action list for this variant, not the
            # separately loaded condition draft or the room's default object.
            first_step = sequence_steps(initial_native, f"Service|StatusPanel|{verb}")[0]
            expect(steps()).to_have_value(re.compile(r"^1\. " + re.escape(first_step)))

        def steps():
            return page.locator(field("native-action-steps")).first

        try:
            load(source)
            for verb, marker, seconds, color, skip in CASES:
                select(verb)
                choose("native-action-kind", WAIT)
                expect(page.locator("#native-action-actor [role=combobox]")).to_have_accessible_name("Figur")
                choose("native-action-actor", ACTOR)
                enter("native-action-amount", "Erreichte Animationsmarker", marker)
                enter("native-action-x", "Maximale Wartezeit (Sekunden)", seconds)
                ui("#native-action-add-selected", click=True)
                expect(steps()).to_have_value(re.compile(rf"Auf {ACTOR} warten: Marker {marker}, höchstens {seconds} s"))
                choose("native-action-kind", "Raumfarbe setzen")
                # This existing action intentionally supplies a color default.
                # Wait until that initialization is painted before replacing it.
                ui(field("native-action-subtitle"), value="#ffffff")
                enter("native-action-amount", "Palettenplatz", 9)
                enter("native-action-subtitle", "Neue Farbe als Hexwert", color_hex(color))
                ui("#native-action-add-selected", click=True)
                expect(steps()).to_have_value(re.compile(rf"Raumfarbe: Platz 9 → {color_hex(color)}$"))
                if skip:
                    ui("input[type=checkbox]", "Mit Escape überspringbar", click=True)
                    ui("input[type=checkbox]", "Mit Escape überspringbar", value="true")
                    ui("button", "Skip-Einstellung speichern", click=True)
                    ui(field("native-project-report"), value="Escape-Überspringen gespeichert")
            download("studio-project-save", "studio-project-download", saved)
            story, raw = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(raw) == expected
            load(saved)
            for verb, marker, seconds, color, skip in CASES:
                select(verb)
                expect(steps()).to_have_value(re.compile(rf"Marker {marker}, höchstens {seconds} s"))
                expect(steps()).to_have_value(re.compile(re.escape(color_hex(color))))
                ui("input[type=checkbox]", "Mit Escape überspringbar", value=str(skip).lower())
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == expected
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-marker-waits.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output / "chrome-last.png"), timeout=8000, animations="disabled")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
