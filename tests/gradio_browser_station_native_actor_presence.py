"""Contract-first Browser check for Actor predicates coexisting with Sound."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from station_actor_presence_composed_contract import CASES, check


LABEL = "Nativer Actor-Aufenthalt: SpeakerRobot"


def run(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, expected_native = check(source)
    expected = parse_document(compose_story_project(story, expected_native))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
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
            field = page.locator(f"#{control} input")
            field.fill(str(value), timeout=60000)
            field.press("Tab", timeout=60000)

        def click(control):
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

        def identity(room, target, predicate, result):
            if predicate is None:
                condition = "sonst/immer"
            else:
                position = "im aktuellen Raum" if result else "nicht im aktuellen Raum"
                condition = f"wenn Actor SpeakerRobot {position}"
            return f"{room} / {target} / Pull [{condition}]"

        try:
            open_project(source)
            for room, target, moved, state, predicate, result in CASES:
                select("native-room", room)
                select("native-hotspot", target)
                select("native-action-verb", "Pull")
                select("native-action-kind", "Objektzustand setzen")
                select("native-action-target", f"Objekt: {moved}")
                number("native-action-amount", state)
                click("native-action-add")
                step(moved, state)
                if predicate is not None:
                    select("native-condition-sequence", identity(room, target, None, None))
                    select("native-condition-object", LABEL)
                    number("native-condition-state", result)
                    click("native-condition-save")
                    expect(page.locator("#native-condition-sequence input")).to_have_value(
                        identity(room, target, predicate, result), timeout=90000)

            saved = output / "station-native-actor-presence.studio.json"
            download("studio-project-save", "studio-project-download", saved)
            new_story, new_native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(story, new_native)) == expected
            open_project(saved)
            for room, target, moved, state, predicate, result in CASES:
                select("native-condition-sequence", identity(room, target, predicate, result))
                step(moved, state)
                if predicate is not None:
                    expect(page.locator("#native-condition-object input")).to_have_value(LABEL, timeout=90000)
                    expect(page.locator("#native-condition-state input")).to_have_value(str(result), timeout=90000)
            linked = output / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {n: sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
            (output / "browser-native-actor-presence.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
