"""Author a native water cycle in the existing Lighthouse project in Chrome."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.palette_animation import PaletteCycle
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project

ROOM = "Harbor"
CYCLE = PaletteCycle("Wasser", 18, 21, 8)
WATER = (90, 135)
SKY = (150, 70)


def run(input_path, compiler, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(input_path.read_text())
    baseline = parse_document(raw)
    room = next(room for room in baseline.rooms if room.name == ROOM)
    expected_room = replace(room, palette_cycles=(*room.palette_cycles, CYCLE))
    expected = replace(baseline, rooms=tuple(expected_room if item is room else item for item in baseline.rooms))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        cycle_status = page.locator("#native-cycle-status textarea, #native-cycle-status input")

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            room_field = page.locator("#native-room input")
            if room_field.input_value() != ROOM:
                room_field.press("ArrowDown")
                page.locator("#native-room").get_by_role("option", name=ROOM, exact=True).click(no_wait_after=True)
            expect(room_field).to_have_value(ROOM, timeout=30000)
            page.locator("#native-room-color-cycles").locator("button").first.press("Enter")
            expect(page.locator("#native-cycle-first")).to_be_visible(timeout=30000)

        def field(id_, value):
            control = page.locator(f"#{id_} input, #{id_} textarea").first
            control.fill(str(value))
            control.press("Tab")
            expect(control).to_have_value(str(value))

        def download(button, widget, path):
            page.locator(button).click()
            link = page.locator(widget + " a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click()
            artifact.value.save_as(str(path))

        def points(id_):
            image = page.locator(f"#{id_} img").first
            expect(image).to_be_visible(timeout=30000)
            url = image.evaluate("(image) => image.currentSrc")
            response = page.request.get(url)
            assert response.ok
            with Image.open(BytesIO(response.body())) as raster:
                assert raster.size == (room.geometry.room_width, room.geometry.room_height)
                rgb = raster.convert("RGB")
                return {name: rgb.getpixel(xy) for name, xy in (("water", WATER), ("sky", SKY))}

        try:
            open_project(input_path)
            field("native-cycle-name", CYCLE.name)
            field("native-cycle-first", 0)
            field("native-cycle-last", 2)
            page.locator("#native-cycle-preview").click()
            expect(cycle_status).to_have_value(re.compile("Kein Farbzyklus angezeigt: .*Index 0"), timeout=30000)
            field("native-cycle-first", CYCLE.first)
            field("native-cycle-last", CYCLE.last)
            field("native-cycle-period", CYCLE.period_ticks)
            field("native-cycle-tick", CYCLE.period_ticks)
            page.locator("#native-cycle-preview").click()
            expect(cycle_status).to_have_value(re.compile("Harbor: Hintergrund nach 8 Ticks"), timeout=30000)
            start, end = points("native-cycle-before"), points("native-cycle-after")
            assert start["water"] != end["water"] and start["sky"] == end["sky"]
            expect(page.locator("#native-cycle-name textarea, #native-cycle-name input").first).to_have_value(CYCLE.name)
            page.locator("#native-cycle-save").click()
            expect(cycle_status).to_have_value("Farbzyklus Wasser für Harbor gespeichert.", timeout=30000)
            saved = evidence / "lighthouse-cycl.studio.json"
            download("#studio-project-save", "#studio-project-download", saved)
            new_story, native = parse_studio_project(saved.read_text())
            assert new_story == story and parse_document(native) == expected
            open_project(saved)
            choose = page.locator("#native-cycle-selected")
            choose.locator("input").first.click(no_wait_after=True)
            option = choose.get_by_role("option", name=CYCLE.name, exact=True)
            expect(option).to_be_visible(timeout=15000)
            option.click(no_wait_after=True)
            expect(page.locator("#native-cycle-first input")).to_have_value(str(CYCLE.first), timeout=30000)
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).locator("xpath=ancestor::button[1]").press("Enter")
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(str(compiler))
            linked = evidence / "adventure.zip"
            download("#native-game-export-button", "#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == expected
                hashes = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            expect(choose.locator("input").first).to_have_value(CYCLE.name)
            page.locator("#native-cycle-remove").click()
            expect(cycle_status).to_have_value("Farbzyklus Wasser für Harbor entfernt.", timeout=30000)
            restored = evidence / "lighthouse-restored.studio.json"
            download("#studio-project-save", "#studio-project-download", restored)
            new_story, native = parse_studio_project(restored.read_text())
            assert new_story == story and parse_document(native) == baseline
            (evidence / "browser-room-cycl.json").write_text(json.dumps({
                "passed": True, "room": ROOM, "linked_sha256": hashes, "preview_before": start,
                "preview_after": end, "removed_restores_project": True,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "room-cycl-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_CYCL_PROJECT"]), Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
        Path(os.environ["ADVENTURE_STUDIO_CYCL_EVIDENCE"]))
