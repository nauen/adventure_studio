"""Convert exact artist bitmap pixels to downloadable native slots in Chrome."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_native_charset import parse_scummc_charset
from test_studio_bitmap_charset import bordered_sheet
from adventure_studio.studio_project import parse_studio_project


def run(source, compiler, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    pattern = evidence / "artist-glyphs.bmp"
    pattern.write_bytes(bordered_sheet())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        compiler_input = page.locator("#studio-scummc-path textarea, #studio-scummc-path input")
        review = page.locator("#native-bitmap-font-status textarea, #native-bitmap-font-status input")
        images = page.locator("#native-bitmap-font-image img")
        slot = page.locator("#native-bitmap-font-slot input")
        build = page.locator("#native-bitmap-font-preview")
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            if not compiler_input.is_visible():
                page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            compiler_input.fill(str(compiler))
            page.get_by_text("Gezeichnetes BMP in eine SCUMM-Schrift wandeln", exact=True).click(no_wait_after=True)
            expect(page.locator("#native-bitmap-font-source")).to_be_visible(timeout=30000)
            page.locator("#native-bitmap-font-source input[type=file]").set_input_files(str(pattern))

            hashes = {}
            for base in (128, 254):
                slot.fill(str(base))
                slot.press("Tab")
                build.click()
                expect(review).to_have_value(re.compile(
                    rf"2 Glyphen in Slots {base} bis {base+1}; SHA-256 [0-9a-f]{{12}}\. "
                    r"CHAR erstellt, keine Spielschrift zugewiesen\."), timeout=60000)
                expect(images.first).to_be_visible(timeout=30000)
                filename = f"glyphen-{base}-{base+1}.char"
                link = page.locator('#native-bitmap-font-download a[download]').first
                expect(link).to_be_visible(timeout=30000)
                with page.expect_download(timeout=60000) as artifact:
                    link.click()
                assert artifact.value.suggested_filename == filename
                output = evidence / filename
                artifact.value.save_as(str(output))
                binary = output.read_bytes()
                native = parse_scummc_charset(binary)
                assert [i for i, g in enumerate(native.glyphs) if g is not None] == [base, base+1]
                assert native.glyphs[base].pixels == bytes((1, 1, 1, 0))
                assert native.glyphs[base+1].pixels == bytes((1, 1))
                hashes[base] = sha256(binary).hexdigest()
                images.first.screenshot(path=str(evidence / f"glyphen-{base}.png"))

            slot.fill("255")
            slot.press("Tab")
            build.click()
            expect(review).to_have_value(re.compile(r"Kein CHAR erzeugt: .*255\."), timeout=60000)
            expect(page.locator("#native-bitmap-font-download a[download]")).to_have_count(0)
            page.locator("#studio-project-save").click()
            project_link = page.locator("#studio-project-download a[download]").first
            expect(project_link).to_be_visible(timeout=60000)
            with page.expect_download(timeout=60000) as artifact:
                project_link.click()
            saved = evidence / "unchanged-lighthouse.studio.json"
            artifact.value.save_as(str(saved))
            assert parse_studio_project(saved.read_text()) == parse_studio_project(source.read_text())
            (evidence / "browser-bitmap-font.json").write_text(json.dumps({
                "passed": True, "source_sha256": sha256(pattern.read_bytes()).hexdigest(),
                "downloads_sha256": hashes, "same_pixels": True, "rejected_slot_overflow": True,
                "project_font_changed": False}, indent=2)+"\n")
        except Exception:
            page.screenshot(path=str(evidence / "browser-bitmap-font-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(*(Path(os.environ[k]) for k in ("ADVENTURE_STUDIO_CHAR_PROJECT", "ADVENTURE_STUDIO_SCUMMC",
                                         "ADVENTURE_STUDIO_BMP_FONT_EVIDENCE")))
