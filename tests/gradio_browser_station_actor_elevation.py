"""Use the normal Studio to author three heights using the ordinary actor action editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, duplicate_sequence_variant,
    replace_sequence_step, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

from test_native_actor_elevation import ACTOR, HEIGHTS, KIND, PANEL, ROOM

LOOK = f"{ROOM} / {PANEL} / LookAt"
IDENTITY = f"{ROOM}|{PANEL}|LookAt"
TARGET = f"native:actor-elevation:{ACTOR}"
LABEL = "Wartungsroboter: Höhe über dem Boden"
NOTICES = ((24, "ROBOT ABOVE FLOOR", 54), (-8, "ROBOT BELOW FLOOR", 76))


def look_caption(height):
    return f"{LOOK} [wenn {ACTOR}: Höhe über dem Boden == {height}]"


def look_identity(height):
    return f"{IDENTITY}|{TARGET}|{height}|=="



def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-actor-elevation.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def control(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            dom = page.locator(f"#{id}")
            selection = dom.get_by_role("combobox")
            if selection.input_value() != label:
                selection.click()
                dom.get_by_role("option", name=label, exact=True).click()
            expect(selection).to_have_value(label, timeout=30000)

        def field(id, value):
            box = control(id)
            expect(box).to_be_visible(timeout=30000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            expect(page.locator(f"{workspace} [data-testid='accordion-content']").first).to_be_hidden()
            choose("native-room", ROOM)
            choose("native-hotspot", PANEL)

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(source)
            expected = initial_native
            for verb, height in HEIGHTS.items():
                choose("native-action-verb", verb)
                choose("native-action-kind", KIND)
                choose("native-action-actor", ACTOR)
                amount = control("native-action-amount")
                expect(amount).to_have_accessible_name("Höhe über dem Boden (Pixel, 0 = Bodenhöhe)")
                expect(control("native-action-x")).to_be_hidden()
                field("native-action-amount", str(height))
                page.locator("#native-action-add").click()
                expect(control("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {verb}")
                expect(control("native-action-steps")).to_have_value(f"1. Figurenhöhe {ACTOR}: {height:+d} Pixel")
                expected = append_sequence_step(expected, ROOM, PANEL, verb, KIND, ACTOR, None, None, height)
            choose("native-action-verb", "LookAt")
            choose("native-action-kind", "Raummeldung anzeigen")
            field("native-notice-text", NOTICES[0][1])
            field("native-notice-x", "120")
            field("native-notice-y", str(NOTICES[0][2]))
            page.locator("#native-action-add").click()
            expect(control("native-condition-selection")).to_have_value(LOOK)
            choose("native-condition-object", LABEL)
            field("native-condition-state", "24")
            page.locator("#native-condition-save").click()
            expect(control("native-condition-sequence")).to_have_value(look_caption(24))
            expect(control("native-condition-state")).to_have_accessible_name(
                "Höhe über dem Boden (Pixel, 0 = Bodenhöhe)")
            expected = append_sequence_step(expected, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                            None, None, None, None, 120, NOTICES[0][2], subtitle=NOTICES[0][1])
            expected = set_sequence_condition(expected, IDENTITY, TARGET, 24)
            field("native-condition-state", "-8")
            page.locator("#native-variant-add").click()
            expect(control("native-condition-sequence")).to_have_value(look_caption(-8))
            choose("native-condition-sequence", look_caption(24))
            choose("native-condition-sequence", look_caption(-8))
            field("native-notice-text", NOTICES[1][1])
            field("native-notice-y", str(NOTICES[1][2]))
            page.locator("#native-action-replace").click()
            expect(control("native-action-steps")).to_have_value(re.compile(NOTICES[1][1]))
            expected = duplicate_sequence_variant(expected, look_identity(24), TARGET, -8)
            expected = replace_sequence_step(expected, look_identity(-8), 0, "Raummeldung anzeigen",
                                             None, None, None, None, 120, NOTICES[1][2], subtitle=NOTICES[1][1])
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            load(saved)
            for verb, height in HEIGHTS.items():
                choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                expect(control("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / {verb}")
                expect(control("native-action-amount")).to_have_value(str(height))
                expect(control("native-action-actor")).to_have_value(ACTOR)
            for height, text, y in NOTICES:
                choose("native-condition-sequence", look_caption(height))
                expect(control("native-condition-object")).to_have_value(LABEL)
                expect(control("native-condition-state")).to_have_value(str(height))
                expect(control("native-notice-text")).to_have_value(text)
                expect(control("native-notice-y")).to_have_value(str(y))
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-actor-elevation.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
