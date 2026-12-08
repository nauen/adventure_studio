"""Insert the bounded object wait in the ordinary Studio and export on mobile."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, append_selected_sequence_step,
                                               compose_story_project, modify_sequence_step)
from gradio_browser_v6_costume_preload import download
from test_native_object_script_running import rule, source_fixture
from test_native_wait_room_object import KIND, PATH


def fixture():
    story, raw = source_fixture(seconds=5)
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Open", "Warten",
                               None, None, None, 12)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Raummeldung anzeigen",
                               None, None, None, None, 120, 54, subtitle="WAIT COMPLETE")
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", KIND,
                               None, None, "AlarmPanel", 2)
    raw = append_selected_sequence_step(raw, "Service|StatusPanel|Close", "Raummeldung anzeigen",
                                        None, None, None, None, 120, 54, subtitle="TIME LIMIT REACHED")
    raw = rule(raw, "AlarmPanel", "running", "MACHINE IS RUNNING")
    return story, compose_story_project(story, raw)


def run(output):
    output.mkdir()
    story, raw = fixture()
    source = output / "original.studio.json"
    source.write_text(canonical_studio_project(story, raw))
    story, raw = parse_studio_project(source.read_text())
    project = parse_document(raw)
    expected = parse_document(modify_sequence_step(
        append_selected_sequence_step(raw, PATH, KIND, None, None, "AlarmPanel", 7), PATH, 1, "Nach oben"))
    service = next(item for item in project.rooms if item.name == "Service")
    target = next(item.label or item.id for item in service.hotspots if item.id == "AlarmPanel")
    saved = output / "saved.studio.json"
    archive = output / "studio.zip"
    ordered = re.compile(r"Auf Objektablauf von AlarmPanel warten, höchstens 7 s.*WAIT COMPLETE", re.S)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=35000)
        for width, load in ((1440, source), (390, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def choose(id, label):
                widget = page.locator(f"#{id}")
                combo = widget.get_by_role("combobox")
                if combo.input_value() != label:
                    combo.click()
                    widget.get_by_role("option", name=label, exact=True).click()
                expect(combo).to_have_value(label)

            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(load))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            if width < 400:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            workspace = "#native-room-workspace"
            if page.locator(f"{workspace} button.label-wrap.open").count():
                page.locator(f"{workspace} button.label-wrap.open").click()
            choose("native-room", "Service")
            choose("native-hotspot", "StatusPanel")
            choose("native-condition-sequence", "Service / StatusPanel / Open [sonst/immer]")
            expect(page.locator("#native-condition-selection textarea")).to_have_value("Service / StatusPanel / Open")
            steps = page.locator("#native-action-steps textarea")
            duration = page.locator("#native-action-amount input")
            if width > 400:
                choose("native-action-kind", KIND)
                choose("native-action-target", target)
                expect(duration).to_have_accessible_name("Maximale Wartezeit (Sekunden)")
                duration.fill("7")
                duration.press("Tab")
                page.locator("#native-action-add-selected").click()
                expect(steps).to_have_value(re.compile(r"WAIT COMPLETE.*Auf Objektablauf von AlarmPanel warten, höchstens 7 s", re.S))
                expect(page.locator("#native-action-step-pick [role=combobox]")).to_have_value(
                    re.compile("Auf Objektablauf von AlarmPanel warten"))
                page.locator("#native-action-step-up").click()
                expect(steps).to_have_value(ordered)
                download(page, "studio-project-save", "studio-project-download", saved)
                saved_story, saved_raw = parse_studio_project(saved.read_text())
                assert saved_story == story and parse_document(saved_raw) == expected
            else:
                expect(steps).to_have_value(ordered)
                picker = page.locator("#native-action-step-pick")
                combo = picker.get_by_role("combobox")
                if "Auf Objektablauf von AlarmPanel warten" not in combo.input_value():
                    combo.click()
                    picker.get_by_role("option", name=re.compile("Auf Objektablauf von AlarmPanel warten")).click()
                expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(KIND)
                expect(page.locator("#native-action-target [role=combobox]")).to_have_value(target)
                expect(duration).to_have_value("7")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == expected
        hashes = {name: sha256(linked.read(name)).hexdigest()
                  for name in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-wait-room-object.json").write_text(json.dumps({
        "linked_sha256": hashes, "project_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
