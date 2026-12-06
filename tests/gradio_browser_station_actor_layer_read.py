"""Author the normal, positive and negative readings of a real Actor state."""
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
                                                set_sequence_condition)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, ACTOR = "Service", "StatusPanel", "SpeakerRobot"
BASE = f"{ROOM}|{PANEL}|Close"
TARGET = f"native:actor-layer:{ACTOR}"
LABEL = "Wartungsroboter: Zeichenebene"
NOTICE = "Raummeldung anzeigen"
OUTPUTS = ((0, "NORMAL DEPTH", 28), (1, "POSITIVE DEPTH", 54), (-1, "NEGATIVE DEPTH", 76))


def authored_input(story, raw):
    for verb, layer in (("Open", 1), ("Pull", -1)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Zeichenreihenfolge der Figur ändern",
                                   ACTOR, None, None, layer)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", NOTICE,
                               None, None, None, None, 120, 28, subtitle="NORMAL DEPTH")
    return canonical_studio_project(story, raw)


def identity(value):
    return f"{BASE}|{TARGET}|{value}|=="


def caption(value):
    return f"{ROOM} / {PANEL} / Close [wenn {ACTOR}: Zeichenebene == {value}]"


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    source.write_text(authored_input(story, raw), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-actor-layer-read.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def control(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            dom = page.locator(f"#{id}")
            selection = dom.get_by_role("combobox")
            print(f"{id}: {label}", flush=True)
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

        def pick(value):
            choose("native-condition-sequence", caption(value))
            expect(control("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / Close")
            expect(control("native-condition-object")).to_have_value(LABEL)
            expect(control("native-condition-state")).to_have_value(str(value))
            expect(control("native-condition-operator")).to_have_value("==")
            expect(control("native-notice-text")).to_be_visible()

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(source)
            choose("native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
            expect(control("native-condition-selection")).to_have_value(f"{ROOM} / {PANEL} / Close")
            choose("native-condition-object", LABEL)
            expect(control("native-condition-state")).to_have_accessible_name(re.compile(r"Zeichenebene"))
            choose("native-condition-operator", "==")
            field("native-condition-state", 0)
            page.locator("#native-condition-save").click()
            pick(0)
            expected = set_sequence_condition(initial_native, BASE, TARGET, 0)
            for value, text, y in OUTPUTS[1:]:
                # Duplicating the zero variant edits only the chosen new branch.
                pick(0)
                field("native-condition-state", value)
                page.locator("#native-variant-add").click()
                expect(page.locator("#native-condition-sequence [role=combobox]")).to_have_value(
                    caption(value), timeout=30000)
                pick(0)
                pick(value)
                expect(control("native-action-step-selection")).to_have_value(
                    f"{ROOM} / {PANEL} / Close / Schritt 1")
                field("native-notice-text", text)
                field("native-notice-y", y)
                page.locator("#native-action-replace").click()
                expect(control("native-action-steps")).to_have_value(re.compile(re.escape(text)))
                expected = duplicate_sequence_variant(expected, identity(0), TARGET, value)
                expected = replace_sequence_step(expected, identity(value), 0, NOTICE,
                                                 None, None, None, None, 120, y, subtitle=text)
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            load(saved)
            for value, text, y in OUTPUTS:
                pick(value)
                expect(control("native-notice-text")).to_have_value(text)
                expect(control("native-notice-y")).to_have_value(str(y))
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-actor-layer-read.json").write_text(json.dumps({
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
