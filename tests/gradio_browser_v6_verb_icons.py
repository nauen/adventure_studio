"""Author two classic action images, persist on mobile, and export the same game."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_verb_presentation import VerbIconBinding
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND
from adventure_studio.studio_project import canonical_studio_project
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download

BINDINGS = (VerbIconBinding("Open", "Relay"), VerbIconBinding("Use", "Coolant"))


def fixture_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Raummeldung anzeigen",
                               None, None, None, None, 120, 54, subtitle="OPEN COMMAND ACTIVE")
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", VERB_PRESENTATION_KIND,
                               None, None, "verb:Open", None, subtitle="Scan")
    for target, verb, availability in (("StatusPanel", "LookAt", "disabled"),
                                       ("StatusPanel", "Close", "hidden"),
                                       ("AlarmPanel", "Pull", "available")):
        raw = append_sequence_step(raw, "Service", target, verb, VERB_PRESENTATION_KIND,
                                   None, None, "verb:Open", availability)
    return story, compose_story_project(story, raw)


def run(output):
    output.mkdir()
    story, raw = fixture_project()
    source = output / "station-existing.studio.json"
    source.write_text(canonical_studio_project(story, raw))
    story, raw = parse_studio_project(source.read_text())
    project = parse_document(raw)
    item_labels = {item.id: item.label for room in project.rooms for item in room.hotspots if item.pickup}
    expected = replace(project, verb_icons=BINDINGS)
    desktop = output / "desktop.studio.json"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=30000)
        for width, label, load in ((1440, "desktop", source), (390, "mobile", desktop)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(load))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")

            def choose(id, value):
                widget = page.locator(f"#{id}")
                combo = widget.get_by_role("combobox")
                if combo.input_value() != value:
                    combo.click()
                    widget.get_by_role("option", name=value, exact=True).click()
                expect(combo).to_have_value(value)

            def action(name, saved):
                choose("studio-verb-icon-action", name)
                expect(page.locator("#studio-verb-icon-status textarea")).to_have_value(f"{name}: {saved}")

            def appearance(name, art, label_text=None):
                choose("studio-verb-icon-art", art)
                page.locator("#studio-verb-icon-save").click()
                expect(page.locator("#studio-verb-icon-status textarea")).to_have_value(
                    f"{name}: {label_text or art}")

            open_icon, use_icon = (item_labels[spec.item_id] for spec in BINDINGS)
            if width == 1440:
                action("Öffnen", "Text")
                appearance("Öffnen", open_icon)
                action("Benutzen", "Text")
                appearance("Benutzen", use_icon)
            else:
                action("Benutzen", use_icon)
                action("Öffnen", open_icon)
                action("Benutzen", use_icon)
                appearance("Benutzen", "Text anzeigen", "Text")
                control = output / "one-restored-to-text.studio.json"
                download(page, "studio-project-save", "studio-project-download", control)
                kept_story, kept_raw = parse_studio_project(control.read_text())
                assert kept_story == story and parse_document(kept_raw) == replace(project, verb_icons=BINDINGS[:1])
                appearance("Benutzen", use_icon)
            path = output / f"{label}.studio.json"
            download(page, "studio-project-save", "studio-project-download", path)
            saved_story, saved_raw = parse_studio_project(path.read_text())
            assert saved_story == story and parse_document(saved_raw) == expected
            if width < 400:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            download(page, "native-game-export-button", "native-game-export-file", output / f"{label}.zip")
            page.context.close()
        browser.close()
    assert desktop.read_bytes() == (output / "mobile.studio.json").read_bytes()
    archive = output / "desktop.zip"
    assert archive.read_bytes() == (output / "mobile.zip").read_bytes()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()).verb_icons == BINDINGS
        hashes = {name: sha256(linked.read(name)).hexdigest()
                  for name in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-verb-icons.json").write_text(json.dumps({
        "linked_sha256": hashes, "project_sha256": sha256(desktop.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
