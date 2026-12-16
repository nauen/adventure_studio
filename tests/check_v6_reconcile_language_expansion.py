"""Normal Lighthouse editor: reconcile an edited source while a language draft is open."""
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_localization import story_text_inventory, validate_story_catalog
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_use_rule
from check_v6_expanded_language_catalog_browser import FIRST, download, load_saved, open_project, pick_option, pointer, store_line
from gradio_browser_saved_language_catalog import prepare

OLD, NEW = "The key once opened the old shed.", "The key now opens the northern shed."


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    source, _, _, _ = prepare(folder)
    story, raw = parse_studio_project(source.read_text())
    raw = author_use_rule(raw, "LanternRoom", "LightSwitch", "Harbor::WorkshopKey", OLD)
    document = parse_document(raw)
    inventory = story_text_inventory(document)
    key_label = next(f"{room.name}: {obj.label}" for room in document.rooms if room.name == "Harbor"
                     for obj in room.hotspots if obj.id == "WorkshopKey")
    key = next(k for k, value in inventory.items() if value == OLD)
    catalog = LanguageCatalog("en", ("de", "en"), tuple(
        LocalizedLine(k, (("de", "Der Schluessel oeffnete den alten Schuppen." if k == key else value), ("en", value)))
        for k, value in inventory.items()))
    validate_story_catalog(document, catalog)
    baseline = folder / "before-draft.studio.json"
    baseline.write_text(canonical_studio_project(story, raw, canonical_catalog_json(catalog)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=20000)
        page = open_project(browser, baseline, 1440)
        try:
            pick_option(page, "studio-language-expansion-target", "Französisch")
            pointer(page, "#studio-language-expansion-start")
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(re.compile(r"^fr · 0 übersetzt ·"))
            store_line(page, FIRST, inventory[FIRST], "Carnet du port", 1)
            store_line(page, key, OLD, "La cle ouvrait la remise.", 2)
            for element, label in (("native-room", "LanternRoom"), ("native-hotspot", "LightSwitch")):
                picker = page.locator(f"#{element} input")
                if picker.input_value() != label:
                    pick_option(page, element, label)
                expect(picker).to_have_value(label)
            answer = page.locator("#native-use-response textarea")
            # Changing room and object replaces the available sources asynchronously.
            # The unique saved rule selects its inventory source automatically.
            expect(page.locator("#native-use-source input")).to_have_value(key_label)
            expect(answer).to_have_value(OLD)
            answer.click()
            answer.press("Control+A")
            answer.press_sequentially(NEW, delay=8)
            answer.press("Tab")
            pointer(page, "#native-use-save")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value("Use-Regel gespeichert")
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(re.compile(r"^fr · 1 übersetzt · .*1 prüfen ·"))
            checkpoint = folder / "after-source-change.studio.json"
            download(page, "studio-project-save", "studio-project-download", checkpoint)
            _, saved, base, draft = load_saved(checkpoint)
            assert story_text_inventory(saved)[key] == NEW and base == catalog
            assert {line.key: line.text for line in draft.lines} == {FIRST: "Carnet du port", key: "La cle ouvrait la remise."}
            print("Source changed in ordinary Use form; old catalog plus both French draft lines persisted.", flush=True)
            # This must be accessible so the author can fix the base row
            # without discarding either previously entered translation.
            old_picker = page.locator("#studio-language-line input")
            expect(old_picker).to_be_visible(timeout=10000)
            pick_option(page, "studio-language-line", re.compile(r"^.*" + re.escape(NEW) + r".*$"))
            expect(page.locator("#studio-language-original textarea")).to_have_value(NEW)
            old = page.locator("#studio-language-translation-1 textarea")
            expect(old).to_have_value("Der Schluessel oeffnete den alten Schuppen.")
            old.click()
            old.press("Control+A")
            old.press_sequentially("Der Schluessel oeffnet jetzt den Nordschuppen.", delay=8)
            old.press("Tab")
            pointer(page, "#studio-language-save")
            expect(page.locator("#studio-language-report textarea")).to_have_value("Übersetzungen übernommen.")
            expect(page.locator("#studio-language-expansion-summary textarea")).not_to_have_value(re.compile(r"Bestehende Übersetzungen prüfen"))
            revised = folder / "after-base-review.studio.json"
            download(page, "studio-project-save", "studio-project-download", revised)
            _, saved, base, draft = load_saved(revised)
            expected = {e.id: dict(e.translations) for e in catalog.lines}
            expected[key] = {"en": NEW, "de": "Der Schluessel oeffnet jetzt den Nordschuppen."}
            assert {e.id: dict(e.translations) for e in base.lines} == expected
            assert {line.key: line.text for line in draft.lines} == {FIRST: "Carnet du port", key: "La cle ouvrait la remise."}
            validate_story_catalog(saved, base)
            page.close()
            page = open_project(browser, revised, 430)
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(re.compile(r"^fr · 1 übersetzt · .*1 prüfen ·"))
            pick_option(page, "studio-language-expansion-line", re.compile(r"^" + re.escape(key) + r" ·"))
            edit = page.locator("#studio-language-expansion-text textarea")
            expect(edit).to_have_value("La cle ouvrait la remise.")
            edit.click()
            edit.press("Control+A")
            edit.press_sequentially("La cle ouvre maintenant la remise du nord.", delay=8)
            edit.press("Tab")
            pointer(page, "#studio-language-expansion-save")
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(re.compile(r"^fr · 2 übersetzt · .*0 prüfen ·"))
            expect(page.locator("#studio-language-expansion-finish")).to_be_disabled()
            after = folder / "after-french-review.studio.json"
            download(page, "studio-project-save", "studio-project-download", after)
            _, _, final_catalog, final_draft = load_saved(after)
            assert final_catalog == base
            assert {line.key: line.text for line in final_draft.lines} == {
                FIRST: "Carnet du port", key: "La cle ouvre maintenant la remise du nord."}
            print("Existing and new translations were reconciled without rewriting the untouched French text.", flush=True)
        except Exception:
            page.screenshot(path=str(folder / "reconcile-failure.png"), timeout=10000)
            (folder / "reconcile-aria.txt").write_text(page.locator("body").aria_snapshot())
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
