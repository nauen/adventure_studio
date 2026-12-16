"""Use the normal Studio to change and restore a native verb's label and key."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_verb_presentation import VERB_AVAILABILITY_LABELS, VERB_PRESENTATION_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, save_custom_verb
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VARIANTS = (("Pull", "Scan", "x"), ("Close", "Open", "o"))


def run(output, *, availability=False, custom=False):
    availability = availability or custom
    variants = (("Pull", None, None, "hidden"), ("Push", None, None, "disabled"),
                ("Close", None, None, "available")) if availability else tuple(
                    (*variant, None) for variant in VARIANTS)
    target, caption = ("LookAt", "Ansehen") if availability else ("Open", "Öffnen")
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    if custom:
        caption = "Scannen"
        raw, target = save_custom_verb(raw, None, caption, 10, 192, ord("z"))
    initial = append_sequence_step(raw, ROOM, PANEL, target, "Raummeldung anzeigen",
                                   None, None, None, None, 120, 54, subtitle="STATUS COMMAND ACTIVE" if availability else "OPEN COMMAND ACTIVE")
    if custom:
        initial = append_sequence_step(initial, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                       None, None, None, None, 120, 54, subtitle="BASE ACTION ACTIVE")
    source.write_text(canonical_studio_project(story, initial), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(source.read_text())
    saved = output / "station-verb-layout.studio.json"
    archive = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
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

        def availability_option(mode):
            return page.locator("#native-verb-availability").get_by_role(
                "radio", name=VERB_AVAILABILITY_LABELS[mode] if mode else "Unverändert", exact=True)

        def field(id, value):
            box = control(id)
            expect(box).to_be_visible(timeout=30000)
            box.fill(value)
            box.press("Tab")
            expect(box).to_have_value(value)

        def load(path, *, mobile=False):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": (430 if custom else 390) if mobile else 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            if mobile:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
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

        def select(verb):
            path = f"{ROOM} / {PANEL} / {verb}"
            choose("native-condition-sequence", f"{path} [sonst/immer]")
            expect(control("native-condition-selection")).to_have_value(path, timeout=30000)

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
            for verb, label, key, mode in variants:
                choose("native-action-verb", verb)
                choose("native-action-kind", VERB_PRESENTATION_KIND)
                choose("native-action-target", caption)
                expect(control("native-notice-text")).to_have_accessible_name("Taste (leer: unverändert)")
                if mode:
                    option = availability_option(mode)
                    option.check()
                    expect(option).to_be_checked()
                else:
                    expect(availability_option(None)).to_be_checked()
                    field("native-action-subtitle", label)
                    field("native-notice-text", key)
                expect(control("native-notice-x")).to_be_hidden()
                page.locator("#native-action-add").click()
                select(verb)
                summary = VERB_AVAILABILITY_LABELS[mode] if mode else f"{label}.*Taste: {key}"
                expect(control("native-action-steps")).to_have_value(re.compile(f"Spielverb {caption}.*{summary}"))
                expected = append_sequence_step(expected, ROOM, PANEL, verb, VERB_PRESENTATION_KIND,
                                                None, None, "verb:" + target, mode, direction=key, subtitle=label)
            download("studio-project-save", "studio-project-download", saved)
            story, stored = parse_studio_project(saved.read_text())
            assert story == initial_story and parse_document(stored) == parse_document(expected)
            load(saved, mobile=availability)
            for verb, label, key, mode in variants:
                select(verb)
                expect(control("native-action-target")).to_have_value(caption)
                if mode:
                    expect(availability_option(mode)).to_be_checked()
                else:
                    expect(control("native-action-subtitle")).to_have_value(label)
                    expect(control("native-notice-text")).to_have_value(key)
            if custom:
                mobile_archive = output / "mobile.zip"
                download("native-game-export-button", "native-game-export-file", mobile_archive)
            if availability:
                load(saved)
                for verb, _label, _key, mode in variants:
                    select(verb)
                    expect(availability_option(mode)).to_be_checked()
            download("native-game-export-button", "native-game-export-file", archive)
            if custom:
                assert archive.read_bytes() == mobile_archive.read_bytes()
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                names = ("tentacle.000", "tentacle.001", "project.json") if custom else ("tentacle.000", "tentacle.001")
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in names}
            (output / "browser-verb-layout.json").write_text(json.dumps({
                "passed": True, "availability": availability, **({"custom": True, "reopen_width": 430} if custom else {}),
                "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), availability="--availability" in sys.argv[2:], custom="--custom" in sys.argv[2:])
