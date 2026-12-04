"""Use the existing editor to move an authored sprite and later test its hitbox."""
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
from lighthouse_movable_lamp_contract import MOVEMENT, ROOM, check


def run(source, evidence, previous=None):
    evidence.mkdir(parents=True, exist_ok=True)
    story, expected = check(source)
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = chrome.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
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
            wrapper = page.locator(f"#{control}")
            field = wrapper.locator("input").first
            if field.input_value(timeout=90000) != label:
                field.click(timeout=120000, no_wait_after=True)
                option = wrapper.get_by_role("option", name=label, exact=True)
                expect(option).to_be_visible(timeout=60000)
                option.click(timeout=90000, no_wait_after=True)
            expect(field).to_have_value(label, timeout=60000)

        def step_position(x, y):
            field = page.locator("#native-action-steps textarea, #native-action-steps input")
            expect(field).to_have_value(re.compile(rf"LampCover.*\b{x}\b.*\b{y}\b"), timeout=90000)

        def download(button, box, path):
            page.locator(f"#{button}").click(timeout=90000, no_wait_after=True)
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(path))

        try:
            saved = evidence / "lighthouse-movable-lamp.studio.json"
            if previous is not None:
                saved.write_bytes(previous.read_bytes())
            else:
                open_project(source)
                select("native-room", ROOM)
                for target, verb, (x, y) in MOVEMENT:
                    select("native-hotspot", target)
                    select("native-action-verb", verb)
                    select("native-action-kind", "Objekt versetzen")
                    select("native-action-target", "Objekt: LampCover")
                    for axis, value in (("x", x), ("y", y)):
                        field = page.locator(f"#native-action-{axis} input")
                        field.fill(str(value), timeout=60000)
                        field.press("Tab", timeout=60000)
                    page.locator("#native-action-add").click(timeout=90000, no_wait_after=True)
                    step_position(x, y)

                download("studio-project-save", "studio-project-download", saved)
            new_story, raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(compose_story_project(new_story, raw)) == expected
            open_project(saved)
            select("native-room", ROOM)
            select("native-hotspot", MOVEMENT[0][0])
            first_identity = f"{ROOM} / {MOVEMENT[0][0]} / {MOVEMENT[0][1]} [sonst/immer]"
            # A fresh load can already display the first label while its older step view is populated.
            # Visit the other saved movement first to force a real change on both selections.
            ordered = tuple(reversed(MOVEMENT)) if page.locator("#native-condition-sequence input").input_value() == first_identity else MOVEMENT
            for target, verb, (x, y) in ordered:
                select("native-condition-sequence", f"{ROOM} / {target} / {verb} [sonst/immer]")
                step_position(x, y)
            linked = evidence / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-movable-lamp.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        finally:
            chrome.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
