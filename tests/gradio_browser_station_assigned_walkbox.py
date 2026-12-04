"""Author two connected Station walkboxes and native rule variants in browser."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, compose_story_project,
    duplicate_sequence_variant, replace_sequence_step, set_sequence_condition)
from station_assigned_walkbox_fixture_contract import prepare

FIRST = "Service / StatusPanel / Open [sonst/immer]"
RESET = "Service / AlarmPanel / Close [sonst/immer]"
RIGHT = "Service / StatusPanel / Open [wenn Actor SpeakerRobot auf Laufbox 2]"
NOT_RIGHT = "Service / StatusPanel / Open [wenn Actor SpeakerRobot nicht auf Laufbox 2]"
TARGET = "Nativer Actor auf Laufbox: SpeakerRobot"
BOX = "Service / 2: ServiceRight"
IDENTITY = "Service|StatusPanel|Open"
PREDICATE = "native:actor-on-walkbox:SpeakerRobot:2"

def expected_authoring(raw):
    raw = prepare(raw)
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Close", "Objektzustand setzen",
                               None, None, "StatusPanel", 1)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Objektzustand setzen",
                               None, None, "StatusPanel", 0)
    raw = set_sequence_condition(raw, IDENTITY, PREDICATE, 1)
    raw = duplicate_sequence_variant(raw, f"{IDENTITY}|{PREDICATE}|1", PREDICATE, 0)
    return replace_sequence_step(raw, f"{IDENTITY}|{PREDICATE}|0", 0, "Objektzustand setzen",
                                 None, None, "StatusPanel", 1)

def run(source, output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    assert sha256(data).hexdigest() == "90b03226035a89648788fb4034a1f3a08bfe519ba840c40ee19ba7a7db61e465"
    story, raw = parse_studio_project(data.decode())
    expected = parse_document(compose_story_project(story, expected_authoring(raw)))
    with sync_playwright() as pw:
        local_binary = os.environ.get("ADVENTURE_STUDIO_TEST_CHROME")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": local_binary} if local_binary else {"channel": "chrome"}))
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=90000)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=60000)
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=90000)

        def select(control, label):
            print(f"Selecting {control}: {label}", flush=True)
            wrapper = page.locator(f"#{control}")
            field = wrapper.locator("input").first
            if field.input_value(timeout=90000) != label:
                field.click(timeout=120000, no_wait_after=True)
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=60000)
                option.click(timeout=90000, no_wait_after=True)
            expect(field).to_have_value(label, timeout=60000)

        def number(control, value):
            print(f"Set {control} to {value}", flush=True)
            field = page.locator(f"#{control} input")
            field.fill(str(value), timeout=60000)
            field.press("Tab", timeout=60000)

        def click(control):
            print(f"Click {control}", flush=True)
            page.locator(f"#{control}").click(timeout=90000, no_wait_after=True)

        def step(target, state):
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(rf"1\. Objekt {target}: Zustand {state}"), timeout=90000)

        def download(button, box, path):
            click(button)
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(path))

        def field(control):
            return page.locator(f"#{control} textarea, #{control} input").first

        def note(text):
            print(f"Await project status: {text}", flush=True)
            expect(field("native-project-report")).to_have_value(re.compile(re.escape(text)), timeout=90000)

        def fill(control, value):
            box = field(control)
            box.fill(value, timeout=60000)
            box.press("Tab", timeout=60000)

        def set_poly(index, text):
            print(f"Set geometry of Walkbox {index}", flush=True)
            number("native-walkbox-index", index)
            expect(field("native-walkbox-selection")).to_have_value(f"Service: Walkbox {index}", timeout=90000)
            fill("native-walkbox-corners", text)
            click("native-walkbox-add")
            note(f"Walkbox {index} für Service gespeichert")

        def name_box(index, name):
            print(f"Name Walkbox {index}: {name}", flush=True)
            number("native-walkbox-index", index)
            expect(field("native-box-name-info")).to_have_value(
                re.compile(rf"Service · Walkbox {index}:"), timeout=90000)
            fill("native-box-name", name)
            click("native-box-name-save")
            note(f"Walkbox {index}: Name gespeichert")

        def add_state(target, verb, state):
            select("native-hotspot", target)
            select("native-action-verb", verb)
            select("native-action-kind", "Objektzustand setzen")
            select("native-action-target", "Objekt: StatusPanel")
            number("native-action-amount", state)
            click("native-action-add")
            step("StatusPanel", state)

        def admitted_browser_download(variable, expected_model):
            provided = os.environ.get(variable)
            if not provided:
                return None
            previous = Path(provided)
            content = previous.read_bytes()
            assert sha256(content).hexdigest() == os.environ[variable + "_SHA256"]
            old_story, old_native = parse_studio_project(content.decode())
            assert old_story == story and parse_document(compose_story_project(story, old_native)) == expected_model
            return previous

        try:
            geometry_model = parse_document(compose_story_project(story, prepare(raw)))
            saved_geometry = admitted_browser_download("ADVENTURE_STUDIO_WALKBOX_GEOMETRY_DOWNLOAD", geometry_model)
            if saved_geometry:
                print("Freshly open the exact prior Browser geometry checkpoint", flush=True)
                open_project(saved_geometry)
                select("native-room", "Service")
            else:
                print("Author the connected polygons in the ordinary Studio", flush=True)
                open_project(source)
                select("native-room", "Service")
                expect(field("native-hotspot")).to_have_value("AlarmPanel", timeout=90000)
                print("Service hotspot and native geometry selectors settled", flush=True)
                set_poly(1, "8,75;160,75;160,144;8,144")
                set_poly(2, "160,75;311,75;311,144;160,144")
                number("native-zplane-box-index", 2)
                expect(field("native-zplane-box-selection")).to_have_value("Service: Walkbox 2", timeout=90000)
                number("native-zplane-box-layer", 1)
                click("native-zplane-box-add")
                note("Walkbox 2 verwendet Z-Ebene 1")
                fill("native-box-routes-connections", "1-2")
                click("native-box-routes-add")
                note("BOXM-Wege für Service gespeichert: 1-2")
                page.get_by_text("Ausgewählte Laufzone benennen", exact=True).click(timeout=90000)
                name_box(1,"ServiceLeft")
                name_box(2,"ServiceRight")

                geometry_file = output/"station-walkbox-geometry.studio.json"
                download("studio-project-save", "studio-project-download", geometry_file)
                geometry_story, geometry_raw = parse_studio_project(geometry_file.read_text())
                assert geometry_story == story and parse_document(compose_story_project(story, geometry_raw)) == geometry_model
                print(f"Geometry checkpoint SHA-256: {sha256(geometry_file.read_bytes()).hexdigest()}", flush=True)

            expect(field("native-hotspot")).to_have_value("AlarmPanel", timeout=90000)
            print("Author the reset action and both assignment-dependent variants", flush=True)
            add_state("AlarmPanel","Close",1)
            expect(field("native-condition-sequence")).to_have_value(RESET, timeout=90000)
            add_state("StatusPanel","Open",0)
            select("native-condition-sequence", FIRST)
            expect(field("native-condition-selection")).to_have_value("Service / StatusPanel / Open",timeout=90000)
            select("native-condition-object", TARGET)
            select("native-condition-box", BOX)
            number("native-condition-state", 1)
            expect(field("native-condition-object")).to_have_value(TARGET, timeout=30000)
            expect(field("native-condition-box")).to_have_value(BOX, timeout=30000)
            click("native-condition-save")
            expect(field("native-condition-sequence")).to_have_value(RIGHT, timeout=90000)
            expect(field("native-condition-box")).to_have_value(BOX, timeout=90000)
            expect(field("native-condition-object")).to_have_value(TARGET, timeout=30000)
            number("native-condition-state", 0)
            click("native-variant-add")
            expect(field("native-condition-sequence")).to_have_value(NOT_RIGHT, timeout=90000)
            select("native-action-kind", "Objektzustand setzen")
            select("native-action-target", "Objekt: StatusPanel")
            number("native-action-amount", 1)
            click("native-action-replace")
            step("StatusPanel",1)

            saved = output/"station-assigned-walkbox.studio.json"
            download("studio-project-save","studio-project-download",saved)
            new_story,new_raw=parse_studio_project(saved.read_text())
            assert new_story==story and parse_document(compose_story_project(story,new_raw))==expected
            print(f"Authored Browser checkpoint SHA-256: {sha256(saved.read_bytes()).hexdigest()}", flush=True)
            open_project(saved)
            for identity, state, marker in ((RIGHT,1,0),(NOT_RIGHT,0,1)):
                select("native-condition-sequence", identity)
                expect(field("native-condition-object")).to_have_value(TARGET, timeout=90000)
                expect(field("native-condition-box")).to_have_value(BOX, timeout=90000)
                expect(field("native-condition-state")).to_have_value(str(state), timeout=90000)
                step("StatusPanel",marker)
            if author_only:
                return
            linked=output/"adventure.zip"
            download("native-game-export-button","native-game-export-file",linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode())==expected
                hashes={n:sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000","tentacle.001")}
            (output/"browser-assigned-walkbox.json").write_text(json.dumps({
                "passed":True,"saved_sha256":sha256(saved.read_bytes()).hexdigest(),"linked_sha256":hashes
            },indent=2)+"\n")
        except Exception:
            if page is not None:
                try:
                    page.screenshot(path=str(output/"browser-last-view.png"), timeout=15000)
                except Exception:
                    pass
            raise
        finally:
            browser.close()

if __name__=="__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), author_only="--author-only" in sys.argv[3:])
