"""Export a real v6 CHAR into an indexed bitmap from the regular Studio."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from test_studio_font_bitmap_export import font


def run(source, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    native = evidence / "artist-source.char"
    # Slots 0 and 255 force the last cell and preserve the sparse in-between
    # positions; the first glyph is offset to the left of the original origin.
    native.write_bytes(font([(-1, -1), *([None] * 254), (0, 0)]))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")
                   ).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                   timeout=60000)
            panel = page.get_by_text("SCUMM-Schrift als indiziertes BMP exportieren", exact=True)
            panel.click(no_wait_after=True)
            upload = page.locator("#native-char-bmp-source input[type=file]")
            expect(page.locator("#native-char-bmp-source")).to_be_visible(timeout=30000)
            upload.set_input_files(str(native))

            def value(elem_id, setting):
                control = page.locator(f"#{elem_id} input")
                control.fill(str(setting))
                control.press("Tab")
                expect(control).to_have_value(str(setting))

            value("native-char-bmp-width", 144)
            value("native-char-bmp-space", 3)
            value("native-char-bmp-palette", 17)
            page.locator("#native-char-bmp-build").click()
            status = page.locator("#native-char-bmp-status textarea, #native-char-bmp-status input")
            expect(status).to_have_value(re.compile(r"2 Glyphen, 144 × 144 Pixel, 17 Palettenfarben"),
                                         timeout=30000)
            preview = page.locator("#native-char-bmp-image img").first
            expect(preview).to_be_visible(timeout=30000)
            preview.screenshot(path=str(evidence / "char-bitmap-preview.png"))

            def download(selector, path):
                link = page.locator(selector).first
                expect(link).to_be_visible(timeout=30000)
                with page.expect_download(timeout=60000) as artifact:
                    link.click()
                artifact.value.save_as(str(path))
                return artifact.value.suggested_filename

            bitmap = evidence / "exported.bmp"
            assert download("#native-char-bmp-download a[download]", bitmap) == "scumm-glyphen.bmp"
            with Image.open(bitmap) as image:
                assert image.mode == "P" and image.size == (144, 144)
                assert tuple(image.getpixel(p) for p in ((2, 2), (3, 3), (4, 3), (3, 4))) == (16, 1, 2, 3)
                assert tuple(image.getpixel(p) for p in ((139, 139), (140, 139), (139, 140))) == (1, 2, 3)
                assert image.getpixel((17, 18)) == 0
            value("native-char-bmp-width", 8)
            page.locator("#native-char-bmp-build").click()
            expect(status).to_have_value(re.compile("Kein BMP erzeugt: .*zu schmal"), timeout=30000)
            expect(page.locator("#native-char-bmp-download a[download]")).to_have_count(0)
            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.locator("#native-char-bmp-build")).to_be_visible(timeout=30000)
            page.locator("#native-char-bmp-build").scroll_into_view_if_needed()
            assert page.locator("#native-char-bmp-build").evaluate(
                "(button) => {const r = button.getBoundingClientRect(); "
                "return r.left >= 0 && r.right <= innerWidth;}")
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator("#studio-project-save").click()
            saved = evidence / "unchanged-lighthouse.studio.json"
            download("#studio-project-download a[download]", saved)
            assert parse_studio_project(saved.read_text()) == parse_studio_project(source.read_text())
            (evidence / "browser-char-bitmap-export.json").write_text(json.dumps({
                "passed": True, "native_source_sha256": sha256(native.read_bytes()).hexdigest(),
                "bitmap_sha256": sha256(bitmap.read_bytes()).hexdigest(), "preserved_slots": [0, 255],
                "project_changed": False, "narrow_geometry_rejected": True}, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(evidence / "char-bitmap-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_CHAR_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_CHAR_BMP_EVIDENCE"]))
