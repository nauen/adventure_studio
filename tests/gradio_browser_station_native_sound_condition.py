"""Author native sound checks through the existing Station 7 Studio controls."""

from contextlib import suppress
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from test_station_native_sound_condition import author_trial


ORIGINAL = "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"


ORIGINAL_STOP = "ff97cdf30df63241a75956c73c1ded651358f44086761ff596ccbfe2dce163b6"
STOP_VARIANT = "Airlock / WindowPanel / Close [sonst/immer]"


def run(source, output, author_only=False, stop=False):
    output.mkdir(parents=True, exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest() == (ORIGINAL_STOP if stop else ORIGINAL)
    story, raw = parse_studio_project(source.read_text())
    if stop:
        from station_native_sound_stop_contract import expected_native_edit
        expected = parse_document(compose_story_project(story, expected_native_edit(raw)))
    else:
        expected = parse_document(compose_story_project(story, author_trial(raw)))
    mode = "native-sound-stop" if stop else "native-sound-condition"
    condition = "Nativer Soundstatus: EvacuationSignal"
    idle = "Airlock / HatchPanel / Pull [wenn Sound EvacuationSignal aus]"
    active = "Airlock / HatchPanel / Pull [wenn Sound EvacuationSignal aktiv]"

    with sync_playwright() as pw:
        binary = os.environ.get("CHROMIUM_PATH")
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"],
                                     **({"executable_path": binary} if binary else {"channel": "chrome"}))
        page = None

        def open_project(path, authoring=False):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            # Browser acceptance needs the local app, not third-party font downloads.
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
            if authoring:
                select("native-room", "Airlock")

        def select(control, label):
            print(f"Selecting {control}: {label}", flush=True)
            wrapper = page.locator(f"#{control}")
            field = wrapper.locator("input").first
            if field.input_value(timeout=60000) != label:
                option = wrapper.get_by_role("option", name=label, exact=True)
                field.click(timeout=120000, no_wait_after=True)
                expect(option).to_be_visible(timeout=60000)
                option.click(timeout=90000, no_wait_after=True)
            expect(field).to_have_value(label, timeout=60000)

        def number(control, value):
            field = page.locator(f"#{control} input")
            field.fill(str(value))
            field.press("Tab")

        def button(control):
            print(f"Clicking {control}", flush=True)
            page.locator(f"#{control}").click(timeout=90000, no_wait_after=True)

        def download(control, file_box, target):
            button(control)
            link = page.locator(f"#{file_box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        def form(kind, target, amount=None):
            select("native-action-kind", kind)
            select("native-action-target", target)
            if amount is not None:
                number("native-action-amount", amount)

        def step_view(value):
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(rf"1\. {re.escape(value)}"), timeout=60000)

        try:
            saved = output / f"station-{mode}.studio.json"
            checkpoint = "SOUND_STOP" if stop else "SOUND_CONDITION"
            previous = os.environ.get(f"ADVENTURE_STUDIO_{checkpoint}_BROWSER_DOWNLOAD")
            if previous:
                supplied = Path(previous).read_bytes()
                assert sha256(supplied).hexdigest() == os.environ[f"ADVENTURE_STUDIO_{checkpoint}_BROWSER_SHA256"]
                saved.write_bytes(supplied)
            elif stop:
                open_project(source, authoring=True)
                select("native-hotspot", "WindowPanel")
                select("native-action-verb", "Close")
                form("Sound stoppen", "Sound: EvacuationSignal")
                button("native-action-add")
                expect(page.locator("#native-condition-sequence input")).to_have_value(STOP_VARIANT, timeout=90000)
                step_view("Sound EvacuationSignal: stoppen")
                download("studio-project-save", "studio-project-download", saved)
            else:
                open_project(source, authoring=True)
                select("native-hotspot", "WindowPanel")
                select("native-action-verb", "Pull")
                form("Sound starten", "Sound: EvacuationSignal")
                button("native-action-add")
                step_view("Sound EvacuationSignal: starten")

                select("native-hotspot", "HatchPanel")
                select("native-action-verb", "Pull")
                form("Objektzustand setzen", "Objekt: WindowPanel", 1)
                button("native-action-add")
                step_view("Objekt WindowPanel: Zustand 1")
                select("native-condition-sequence", "Airlock / HatchPanel / Pull [sonst/immer]")
                select("native-condition-object", condition)
                number("native-condition-state", 0)
                button("native-condition-save")
                expect(page.locator("#native-condition-sequence input")).to_have_value(idle, timeout=60000)

                select("native-condition-object", condition)
                number("native-condition-state", 1)
                button("native-variant-add")
                expect(page.locator("#native-condition-sequence input")).to_have_value(active, timeout=60000)
                step_view("Objekt WindowPanel: Zustand 1")
                form("Objektzustand setzen", "Objekt: WindowPanel", 2)
                button("native-action-replace")
                step_view("Objekt WindowPanel: Zustand 2")

                download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(story, new_raw)) == expected
            open_project(saved)
            if stop:
                select("native-condition-sequence", STOP_VARIANT)
                step_view("Sound EvacuationSignal: stoppen")
            for identity, value, state in (() if stop else ((idle, 0, 1), (active, 1, 2))):
                select("native-condition-sequence", identity)
                expect(page.locator("#native-condition-object input")).to_have_value(condition, timeout=60000)
                expect(page.locator("#native-condition-state input")).to_have_value(str(value), timeout=60000)
                step_view(f"Objekt WindowPanel: Zustand {state}")
            if author_only:
                return

            linked = output / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                assert bundle.read("story.json").decode() == story
                hashes = {n: sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
            (output / f"browser-{mode}.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "continued_from_chrome_download": bool(previous),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                with suppress(BrowserError):
                    page.screenshot(path=str(output / "station-native-sound-browser-last.png"), timeout=20000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), "--author-only" in sys.argv[3:],
        stop="--stop" in sys.argv[3:])
