"""Recover and use the exact native Lighthouse mask through the regular room editor."""

from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project


ROOM = "MachineRoom"


def run(evidence: Path, source: Path, native_file: Path):
    evidence.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    room = next(r for r in original.rooms if r.name == ROOM)
    expected = room.zplanes[0].pixels
    size = (room.geometry.room_width, room.geometry.room_height)
    assert size == (320, 200) and expected.count(1) == 7616
    blank = evidence / "temporarily-translucent.png"
    Image.new("L", size).save(blank)

    def verify_image(data):
        with Image.open(BytesIO(data)) as decoded:
            assert decoded.size == size
            assert decoded.convert("L").tobytes() == bytes(p * 255 for p in expected)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def open_project(path):
            nonlocal page
            if page is not None:
                page.close()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=60000)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
            expect(status()).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                          timeout=60000)

        def status():
            return page.locator("#native-project-report textarea, #native-project-report input")

        def select_room():
            field = page.locator("#native-room input")
            if field.input_value() != ROOM:
                field.press("ArrowDown", no_wait_after=True)
                option = page.locator("#native-room").get_by_role("option", name=ROOM, exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(ROOM, timeout=30000)

        def receive(field, target):
            link = page.locator(f"{field} a[download]").first
            expect(link).to_be_visible(timeout=180000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(target))

        def save(target):
            page.locator("#studio-project-save").press("Enter", no_wait_after=True)
            receive("#studio-project-download", target)

        try:
            open_project(source)
            select_room()
            page.locator("#native-zplane-file input[type=file]").set_input_files(str(blank))
            page.locator("#native-zplane-add").press("Enter", no_wait_after=True)
            expect(status()).to_have_value(re.compile("Z-Ebene 1 für MachineRoom gespeichert"), timeout=30000)
            staged = evidence / "blank-mask.studio.json"
            save(staged)
            changed_story, changed_mask = parse_studio_project(staged.read_text())
            assert changed_story == story
            temp = parse_document(changed_mask)
            transparent = next(r for r in temp.rooms if r.name == ROOM)
            assert transparent.zplanes[0].pixels == bytes(size[0] * size[1])
            assert replace(temp, rooms=tuple(room if r.name == ROOM else r for r in temp.rooms)) == original
            assert replace(transparent, zplanes=room.zplanes) == room

            pane = page.locator("#native-zplane-exchange")
            pane.get_by_text("Native Z-Ebene als Bild öffnen", exact=True).click()
            pane.locator("input[type=file]").set_input_files(str(native_file))
            automatic = pane.get_by_role("checkbox", name="Maße des gewählten Raums verwenden")
            automatic.uncheck()
            width = pane.locator("#native-zplane-exchange-width input")
            expect(width).to_be_enabled(timeout=30000)
            width.fill("319")
            width.press("Tab")
            pane.locator("#native-zplane-exchange-review").click()
            report = pane.locator("#native-zplane-exchange-status textarea, #native-zplane-exchange-status input")
            expect(report).to_have_value(re.compile(r"Keine gültige Z-Maske: .*Vielfaches"), timeout=30000)
            adopt = pane.locator("#native-zplane-exchange-adopt")
            expect(adopt).to_be_disabled()
            automatic.check()
            expect(width).to_be_disabled(timeout=30000)
            pane.locator("#native-zplane-exchange-review").click()
            expect(report).to_have_value(re.compile(r"ZP01: 320 × 200 Pixel, 7616 verdeckend.*Noch nicht übernommen"),
                                         timeout=30000)
            preview = pane.locator("#native-zplane-exchange-preview img").first
            expect(preview).to_be_visible(timeout=30000)
            response = page.request.get(preview.evaluate("(image) => image.currentSrc"))
            assert response.ok
            verify_image(response.body())
            for kind in ("bmp","png"):
                output = evidence / f"machine-room-mask.{kind}"
                receive(f"#native-zplane-exchange-{kind}", output)
                verify_image(output.read_bytes())

            # The checked native geometry is still only a review until Apply.
            untouched = evidence / "reviewed-but-not-applied.studio.json"
            save(untouched)
            assert parse_studio_project(untouched.read_text()) == (changed_story, changed_mask)
            adopt.click()
            expect(status()).to_have_value("Native Z-Maske für MachineRoom gespeichert.", timeout=30000)
            project = evidence / "restored-mask.studio.json"
            save(project)
            after_story, after_native = parse_studio_project(project.read_text())
            assert after_story == story and parse_document(after_native) == original

            open_project(project)
            select_room()
            linked = evidence / "adventure.zip"
            page.locator("#native-game-export-button").press("Enter", no_wait_after=True)
            receive("#native-game-export-file", linked)
            with ZipFile(linked) as bundle:
                assert parse_document(bundle.read("project.json").decode()) == original
                assert bundle.read("story.json").decode() == story
                hashes = {n: sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
            (evidence / "browser-zplane-exchange.json").write_text(json.dumps({
                "passed": True, "room": ROOM, "size": size, "occluding_pixels": expected.count(1),
                "pixel_sha256": sha256(expected).hexdigest(),
                "authored_sha256": sha256(project.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            with suppress(BrowserError):
                if page is not None:
                    page.screenshot(path=str(evidence / "browser-zplane-exchange-failure.png"), timeout=5000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_ZPLANE_EXCHANGE_EVIDENCE"]),
        Path(os.environ["ADVENTURE_STUDIO_ZPLANE_EXCHANGE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_ZPLANE_EXCHANGE_RESOURCE"]))
