"""Write a native signed random assignment in the ordinary Studio editor."""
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
from adventure_studio.studio_sequences import (append_sequence_step, compose_story_project,
                                                duplicate_sequence_variant, replace_sequence_step,
                                                set_sequence_skippable)
from examples.build_station import EXAMPLE, author_project
from station_random_value_contract import random_fixture

ROOM, PANEL = "Service", "StatusPanel"
VAR, KIND = "var:Chance", "Spielvariable zufällig setzen"
NOTICE = "Raummeldung anzeigen"
OUTPUTS = random_fixture()
MINIMUM, MAXIMUM = OUTPUTS[0][0], OUTPUTS[-1][0]


def authored_input(story, raw):
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen", None, None, VAR, 7)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Warten", None, None, None, 3)
    raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Close", True)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", NOTICE,
                               None, None, None, None, 120, 102, subtitle="NOT DRAWN YET")
    base = f"{ROOM}|{PANEL}|Pull"
    for value, text, y in OUTPUTS:
        raw = duplicate_sequence_variant(raw, base, VAR, value)
        raw = replace_sequence_step(raw, f"{base}|{VAR}|{value}", 0, NOTICE,
                                    None, None, None, None, 120, y, subtitle=text)
    return canonical_studio_project(story, raw)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    source.write_text(authored_input(story, raw), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-random-value.studio.json"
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
            box.fill(str(value))
            box.press("Tab")
            expect(box).to_have_value(str(value))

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

        def assert_random():
            expect(control("native-action-amount")).to_have_value(str(MINIMUM))
            expect(control("native-action-x")).to_have_value(str(MAXIMUM))
            expect(control("native-action-target")).to_have_value("Chance")

        try:
            load(source)
            sequence = f"{ROOM} / {PANEL} / Close"
            choose("native-condition-sequence", f"{sequence} [sonst/immer]")
            expect(control("native-condition-selection")).to_have_value(sequence)
            choose("native-action-kind", KIND)
            expect(control("native-action-amount")).to_have_accessible_name("Kleinster Zufallswert")
            expect(control("native-action-x")).to_have_accessible_name("Größter Zufallswert")
            choose("native-action-target", "Chance")
            field("native-action-amount", MINIMUM)
            field("native-action-x", MAXIMUM)
            page.locator("#native-action-add-selected").click()
            expect(control("native-action-steps")).to_have_value(re.compile("Spielvariable Chance: Zufallswert"))
            assert_random()
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            expected = append_sequence_step(initial_native, ROOM, PANEL, "Close", KIND,
                                            None, None, VAR, MINIMUM, MAXIMUM)
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            load(saved)
            choose("native-condition-sequence", f"{sequence} [sonst/immer]")
            choose("native-action-step-pick", f"2. Spielvariable Chance: Zufallswert von {MINIMUM} bis {MAXIMUM}")
            expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(KIND)
            assert_random()
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-random-value.json").write_text(json.dumps({
                "passed": True, "bounds": [MINIMUM, MAXIMUM], "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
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
