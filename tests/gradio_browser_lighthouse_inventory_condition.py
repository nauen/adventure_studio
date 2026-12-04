"""Author two inventory branches visually and download the exact reopened game's export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from lighthouse_inventory_condition_contract import (COLORS, COUNT_COMPARISONS, ITEM, OBJECT,
                                                       ROOM, VERB, contract)


def run(source, evidence, *, count=False):
    evidence.mkdir(parents=True, exist_ok=True)
    story, expected, index, label = contract(source, count=count)
    expect.set_options(timeout=90000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def open_project(path, *, authoring=False):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=90000)
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            if authoring:
                select("native-room", ROOM)
                select("native-hotspot", OBJECT)

        def field(control):
            return page.locator(f"#{control} input").first

        def select(control, value):
            box = field(control)
            if box.input_value(timeout=90000) != value:
                box.click(timeout=90000)
                page.locator(f"#{control}").get_by_role("option", name=value, exact=True).click(timeout=90000)
            expect(box).to_have_value(value)

        def fill(control, value):
            box = field(control)
            box.fill(str(value), timeout=90000)
            box.press("Tab", timeout=90000)

        def click(control):
            page.locator(f"#{control}").click(timeout=90000, no_wait_after=True)

        def color(owns):
            value = page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
            value.fill("#" + bytes(COLORS[owns]).hex(), timeout=90000)
            value.press("Tab", timeout=90000)

        def color_saved(owns):
            expect(page.locator("#native-action-steps textarea, #native-action-steps input")).to_have_value(
                re.compile(f"Raumfarbe: Platz {index}.*#{bytes(COLORS[owns]).hex()}"))

        def download(button, wrapper, file):
            click(button)
            link = page.locator(f"#{wrapper} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(timeout=90000, no_wait_after=True)
            artifact.value.save_as(str(file))

        prefix = f"{ROOM} / {OBJECT} / {VERB}"
        variants = {owns: f"{prefix} [wenn {ITEM} " + ("im Inventar]" if owns else "nicht im Inventar]")
                    for owns in COLORS}
        if count:
            variants = {owns: f"{prefix} [wenn Inventaranzahl {operator} {value}]"
                        for owns, (operator, value) in COUNT_COMPARISONS.items()}

        def values(owns):
            return COUNT_COMPARISONS[owns] if count else ("==", int(owns))

        def condition(owns):
            operator, value = values(owns)
            if count:
                select("native-condition-operator", operator)
            fill("native-condition-state", value)

        try:
            saved = evidence / "lighthouse-inventory-condition.studio.json"
            previous = os.environ.get("ADVENTURE_STUDIO_INVENTORY_POSSESSION_DOWNLOAD")
            if previous:
                data = Path(previous).read_bytes()
                assert sha256(data).hexdigest() == os.environ["ADVENTURE_STUDIO_INVENTORY_POSSESSION_SHA256"]
                saved.write_bytes(data)
            else:
                open_project(source, authoring=True)
                select("native-action-verb", VERB)
                select("native-action-kind", "Raumfarbe setzen")
                # The default number is already 1 before this action is selected.
                # Wait for the action-specific form, not a value shared with the old form.
                amount = field("native-action-amount")
                expect(amount).to_have_accessible_name("Palettenplatz (0–255)")
                expect(page.locator("#native-action-subtitle textarea, #native-action-subtitle input")
                       ).to_have_accessible_name("Neue Farbe als Hexwert")
                fill("native-action-amount", index)
                color(False)
                expect(amount).to_have_value(str(index))
                click("native-action-add")
                color_saved(False)
                select("native-condition-sequence", prefix + " [sonst/immer]")
                # A selected interaction can appear before its editable draft arrives.
                # That initial load writes all condition controls together.
                expect(page.locator("#native-condition-selection textarea, #native-condition-selection input")
                       ).to_have_value(prefix)
                select("native-condition-object", label)
                condition(False)
                expect(field("native-condition-object")).to_have_value(label)
                expect(field("native-condition-operator")).to_have_value(values(False)[0])
                expect(field("native-condition-state")).to_have_value(str(values(False)[1]))
                click("native-condition-save")
                expect(field("native-condition-sequence")).to_have_value(variants[False])
                condition(True)
                expect(field("native-condition-object")).to_have_value(label)
                expect(field("native-condition-operator")).to_have_value(values(True)[0])
                expect(field("native-condition-state")).to_have_value(str(values(True)[1]))
                click("native-variant-add")
                expect(field("native-condition-sequence")).to_have_value(variants[True])
                color_saved(False)
                color(True)
                click("native-action-replace")
                color_saved(True)
                download("studio-project-save", "studio-project-download", saved)
            new_story, new_raw = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(new_raw) == expected
            open_project(saved)
            for owns, selection in reversed(tuple(variants.items())):
                select("native-condition-sequence", selection)
                expect(field("native-condition-object")).to_have_value(label)
                operator, value = values(owns)
                expect(field("native-condition-operator")).to_have_value(operator)
                expect(field("native-condition-state")).to_have_value(str(value))
                color_saved(owns)
            linked = evidence / "adventure.zip"
            download("native-game-export-button", "native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-inventory-condition.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(evidence / "browser-last.png"), timeout=20000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), count="--count" in sys.argv[3:])
