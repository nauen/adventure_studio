"""Small browser regression: changing room targets must keep the authored guard."""
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import set_sequence_condition
from gradio_browser_v6_costume_preload import download

GUARDS = (
    ("LanternRoom", "LightSwitch", "Push", "Workshop::DoorLocalRestorePower", 2),
    ("Harbor", "HarborMaster", "TalkTo", "LanternRoom::LampCover", 0),
)


def run(project, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(project.read_text())
    expected = raw
    for room, hotspot, verb, target, old in GUARDS:
        expected = set_sequence_condition(expected, f"{room}|{hotspot}|{verb}|{target}|{old}", target, 1)
    target_file = output / "saved-cross-room-guards.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(30000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        changes = []

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))

        def locator(id_):
            return page.locator(f"#{id_} input, #{id_} textarea")

        def select(guard, state):
            room, hotspot, verb, reference, _ = guard
            label = f"{room} / {hotspot} / {verb} [wenn {reference}={state}]"
            chooser = locator("native-condition-sequence")
            if chooser.input_value() != label:
                chooser.click()
                page.locator("#native-condition-sequence").get_by_role("option", name=label, exact=True).click()
            expect(chooser).to_have_value(label)
            expect(locator("native-condition-selection")).to_have_value(f"{room} / {hotspot} / {verb}")
            expect(locator("native-condition-object")).to_have_value(reference.replace("::", ": "))
            expect(locator("native-condition-state")).to_have_value(str(state))

        def record_change(event):
            if "/queue/join" in event.url and event.method == "POST":
                params = event.post_data_json
                if "event_data" in params:
                    changes.append((params.get("fn_index"), params["event_data"]))

        page.on("request", record_change)
        try:
            open_project(project)
            for guard in GUARDS:
                select(guard, guard[-1])
                locator("native-condition-state").fill("1")
                page.locator("#native-condition-save").click()
                room, hotspot, verb, reference, _ = guard
                expect(locator("native-condition-sequence")).to_have_value(
                    f"{room} / {hotspot} / {verb} [wenn {reference}=1]")
                select(guard, 1)
            download(page, "studio-project-save", "studio-project-download", target_file)
            assert parse_studio_project(target_file.read_text()) == (story, expected)
            open_project(target_file)
            for guard in GUARDS[::-1]:
                select(guard, 1)
            page.screenshot(path=str(output / "reopened.png"), timeout=5000)
        except Exception:
            page.screenshot(path=str(output / "failure.png"), timeout=5000)
            raise
        finally:
            (output / "queued-events.json").write_text(json.dumps(changes, indent=2))
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["LH_PROJECT"]), Path(os.environ["LH_EVIDENCE"]))
