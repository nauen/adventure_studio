"""Author a remote start from the regular Studio action editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, append_selected_sequence_step, compose_story_project
from adventure_studio.scumm_room_object_start import START_ROOM_OBJECT_KIND as KIND
from gradio_browser_v6_costume_preload import download
from test_native_object_script_running import rule, source_fixture

ACTION = "Service / StatusPanel / Open"
KEY = "Service|StatusPanel|Open"


def run(output):
    output.mkdir()
    story, raw = source_fixture(seconds=8)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Warten",
                               None, None, None, 1)
    raw = rule(raw, "AlarmPanel", "running", "MACHINE IS RUNNING")
    raw = rule(raw, "AlarmPanel", "stopped", "MACHINE IS STOPPED")
    source = output / "original.studio.json"
    source.write_text(canonical_studio_project(story, compose_story_project(story, raw)))
    story, raw = parse_studio_project(source.read_text())
    project = parse_document(raw)
    expected = parse_document(append_selected_sequence_step(
        raw, KEY, KIND, None, None, "AlarmPanel:Pull", None))
    service = next(item for item in project.rooms if item.name == "Service")
    alarm = next(h for h in service.hotspots if h.id == "AlarmPanel")
    target = f"{alarm.label}: Ziehen"
    saved = output / "saved.studio.json"
    archive = output / "studio.zip"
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
            choose("native-condition-sequence", ACTION + " [sonst/immer]")
            expect(page.locator("#native-condition-selection textarea")).to_have_value(ACTION)
            steps = page.locator("#native-action-steps textarea")
            action_form = page.locator("#native-action-kind [role=combobox]")
            if width > 400:
                choose("native-action-kind", KIND)
                choose("native-action-target", target)
                page.locator("#native-action-add-selected").click()
                expect(steps).to_have_value(re.compile(r"Warten: 1 s.*AlarmPanel: Ziehen auslösen", re.S))
                download(page, "studio-project-save", "studio-project-download", saved)
                stored_story, stored_raw = parse_studio_project(saved.read_text())
                assert stored_story == story and parse_document(stored_raw) == expected
            else:
                expect(steps).to_have_value(re.compile(r"Warten: 1 s.*AlarmPanel: Ziehen auslösen", re.S))
                picker = page.locator("#native-action-step-pick")
                combo = picker.get_by_role("combobox")
                if "AlarmPanel: Ziehen auslösen" not in combo.input_value():
                    combo.click()
                    picker.get_by_role("option", name=re.compile("AlarmPanel: Ziehen auslösen")).click()
                expect(action_form).to_have_value(KIND)
                expect(page.locator("#native-action-target [role=combobox]")).to_have_value(target)
                download(page, "native-game-export-button", "native-game-export-file", archive)
            page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == expected
        hashes = {name: sha256(linked.read(name)).hexdigest()
                  for name in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-start-room-object.json").write_text(json.dumps({
        "linked_sha256": hashes, "project_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
