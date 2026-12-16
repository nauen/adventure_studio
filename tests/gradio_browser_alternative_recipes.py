"""Real Chrome: add an alternative recipe, confirm, sync, save and reopen."""
from dataclasses import replace
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.scumm_project import parse_document
from test_alternative_recipes import alternative_story


def run(evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    full = alternative_story()
    initial = replace(full, recipes=full.recipes[:1])
    fixture = evidence / "initial.studio.json"
    fixture.write_text(canonical_studio_project(canonical_story_json(initial)), encoding="utf-8")
    report = {"passed": False}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        story_report = page.locator("#story-change-report textarea, #story-change-report input")
        link = page.locator("#studio-project-download a[download]").first

        def tab(name):
            control = page.get_by_role("tab", name=name, exact=True)
            control.press("Enter", no_wait_after=True)
            expect(control).to_have_attribute("aria-selected", "true", timeout=30000)

        def sync():
            page.locator("#native-sync").press("Enter", no_wait_after=True)
            expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(story_report).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab("Native Interaktionsabläufe")
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=60000)
            sync()

        def save(path):
            previous = link.get_attribute("href") if link.count() else None
            # This updates a local download link; there is no page navigation.
            page.locator("#studio-project-save").press("Enter", no_wait_after=True)
            expect(link).to_be_visible(timeout=60000)
            if previous:
                expect(link).not_to_have_attribute("href", previous, timeout=60000)
            with page.expect_download(timeout=60000) as download:
                link.click(no_wait_after=True)
            download.value.save_as(str(path))
            return parse_studio_project(path.read_text(encoding="utf-8"))

        try:
            load(fixture)
            tab("Rätsel")
            expect(page.locator("#story-recipe-select input")).to_have_value(
                "Handle (Workshop) + Wire (Workshop) → Key (Workshop)", timeout=30000)
            page.locator("#story-add-recipe-title textarea").fill("Repair with tape")
            for name, value in (("first", "Handle"), ("second", "Tape"), ("result-id", "Key")):
                field = page.locator(f"#story-add-recipe-{name}")
                field.get_by_role("combobox").click()
                field.get_by_role("option", name=f"{value} (Workshop)", exact=True).click()
            page.locator("#story-add-recipe").click(no_wait_after=True)
            expect(story_report).to_have_value(re.compile("VORSCHAU.*recipe Recipe1", re.S), timeout=60000)
            page.screenshot(path=str(evidence / "recipe-proposal.png"), full_page=True)
            page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click(no_wait_after=True)
            expect(story_report).to_have_value(re.compile("ÜBERNOMMEN:.*recipe Recipe1", re.S), timeout=60000)
            tab("Native Interaktionsabläufe")
            sync()
            saved = evidence / "alternative.studio.json"
            raw, native = save(saved)
            changed = parse_story_document(raw)
            assert changed.items == initial.items
            assert changed.recipes == (full.recipes[0], replace(full.recipes[1], id="Recipe1"))
            room, = parse_document(native).rooms
            assert len(room.combine_rules) == 2
            assert {r.result_id for r in room.combine_rules} == {"Key"}
            assert sum(h.id == "Key" for h in room.hotspots) == 1
            report["saved_existing_result_without_mutation"] = True

            load(saved)
            tab("Rätsel")
            page.locator("#story-recipe-select input").click(no_wait_after=True)
            page.get_by_role("option", name="Handle (Workshop) + Tape (Workshop) → Key (Workshop)", exact=True).click(no_wait_after=True)
            for id_, value in (("title", "Repair with tape"), ("first", "Handle (Workshop)"),
                               ("second", "Tape (Workshop)"), ("result", "Key")):
                expect(page.locator(f"#story-recipe-{id_} textarea, #story-recipe-{id_} input")).to_have_value(value, timeout=30000)
            page.screenshot(path=str(evidence / "recipe-reopened.png"), full_page=True)
            tab("Native Interaktionsabläufe")
            assert save(evidence / "reopened.studio.json") == (raw, native)
            report.update(passed=True, reopened=True)
        finally:
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n")
            if not report["passed"]:
                page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_RECIPE_EVIDENCE"]))
