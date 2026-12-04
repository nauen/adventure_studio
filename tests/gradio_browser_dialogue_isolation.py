"""Reopen the recorded shared Costume and split one speaker in the native editor."""
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import dialogue_animation_lines


def run(fixture, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    raw = fixture.read_text(encoding="utf-8")
    initial = parse_document(raw)
    label, _ = next(pair for pair in dialogue_animation_lines(raw) if pair[0].startswith("SpeakerWitness /"))
    actors = {a.id: a.costume for a in initial.actors}
    original = actors["SpeakerWitness"]
    assert actors["SpeakerHarborKeeper"] == original
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
        tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
        tab.press("Enter", no_wait_after=True)
        expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
        page.locator("#native-project-file input[type=file]").set_input_files(str(fixture))
        status = page.locator("#native-project-report textarea")
        expect(status).to_have_value("Natives Projekt geladen und validiert", timeout=60000)
        dropdown = page.locator("#native-dialogue-line")
        entry = dropdown.get_by_role("combobox")
        expect(entry).to_be_enabled(timeout=30000)
        if entry.input_value() != label:
            entry.press("ArrowDown", no_wait_after=True)
            option = dropdown.get_by_role("option", name=label, exact=True)
            expect(option).to_be_visible(timeout=30000)
            option.click(no_wait_after=True)
        expect(entry).to_have_value(label, timeout=30000)
        page.get_by_text("PNG-Datei direkt für diese Dialogzeile importieren", exact=True).locator(
            "xpath=ancestor::button[1]").press("Enter", no_wait_after=True)
        panel = page.locator("#native-dialogue-costume-isolation textarea, #native-dialogue-costume-isolation input")
        expect(panel).to_have_value(re.compile("vollständige Costume"), timeout=30000)
        page.locator("#native-dialogue-costume-isolate").press("Enter", no_wait_after=True)
        expect(status).to_have_value("Kostümkopie für diese Figur gespeichert", timeout=30000)
        expect(panel).to_have_value(re.compile("gehört bereits nur dieser Figur"), timeout=30000)
        page.locator("#native-project-export-button").press("Enter", no_wait_after=True)
        link = page.locator("#native-project-export-file a[download]").first
        expect(link).to_be_visible(timeout=60000)
        with page.expect_download() as downloaded:
            link.click(no_wait_after=True)
        saved = evidence / "speaker-private-costume.json"
        downloaded.value.save_as(str(saved))
        after = parse_document(saved.read_text(encoding="utf-8"))
        costumes = {a.id: a.costume for a in after.actors}
        assert costumes == {**actors, "SpeakerWitness": original + "_SpeakerWitness"}
        copies = {c.name: c for c in after.costumes}
        assert copies[original].frames == copies[costumes["SpeakerWitness"]].frames
        assert copies[original].animations == copies[costumes["SpeakerWitness"]].animations
        assert after.dialogue_animation_cues == initial.dialogue_animation_cues
        (evidence / "browser-isolation-report.json").write_text(json.dumps({
            "passed": True, "costumes": costumes, "preview": panel.input_value(),
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(Path(os.environ["DIALOGUE_ISOLATION_FIXTURE"]), Path(os.environ["DIALOGUE_ISOLATION_EVIDENCE"]))
