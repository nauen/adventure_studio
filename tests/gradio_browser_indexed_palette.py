"""Use both indexed palette operations inside the real visual room editor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_indexed_palette import read_indexed_artwork
from adventure_studio.studio_project import parse_studio_project
from test_studio_indexed_palette import PHOTO, SWATCHES


def run(lighthouse, out, imgremap, palcat, reference=None):
    out.mkdir(parents=True, exist_ok=True)
    photo, swatch = out / "bild.bmp", out / "farben.bmp"
    photo.write_bytes(PHOTO.bmp())
    swatch.write_bytes(SWATCHES.bmp())
    combined = out / "scummc-verbunden.bmp"
    if reference is None:
        subprocess.run([imgremap, "-from", "1", "-to", "2", photo], check=True)
        # Native palcat shifts the indices of the selected second picture.
        subprocess.run([palcat, "-o", combined, "-i", photo, swatch, photo], check=True)
        expected_swap = read_indexed_artwork(photo.with_suffix(".bmp.map").read_bytes())
        expected_join = read_indexed_artwork(combined.read_bytes())
    else:
        assert (reference / photo.name).read_bytes() == photo.read_bytes()
        assert (reference / swatch.name).read_bytes() == swatch.read_bytes()
        expected_swap = read_indexed_artwork((reference / "bild.bmp.map").read_bytes())
        expected_join = read_indexed_artwork((reference / combined.name).read_bytes())

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(lighthouse))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")
                   ).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                   timeout=60000)
            page.get_by_text("Indizierte Bildpaletten bearbeiten", exact=True).click(no_wait_after=True)
            expect(page.locator("#native-palette-swap-source")).to_be_visible(timeout=30000)
            page.locator("#native-palette-swap-source input[type=file]").set_input_files(str(photo))

            def value(id_, value):
                control = page.locator(f"#{id_} input")
                control.fill(str(value))
                control.press("Tab")
                expect(control).to_have_value(str(value))

            def download(selector, path):
                link = page.locator(selector).first
                expect(link).to_be_visible(timeout=30000)
                with page.expect_download(timeout=60000) as artifact:
                    link.click()
                artifact.value.save_as(str(path))

            value("native-palette-swap-first", 1)
            value("native-palette-swap-second", 2)
            page.locator("#native-palette-swap-button").click()
            caption = page.locator("#native-palette-swap-status textarea, #native-palette-swap-status input")
            expect(caption).to_have_value(re.compile("Plätze 1 und 2 getauscht"), timeout=30000)
            swapped = out / "studio-getauscht.bmp"
            download("#native-palette-swap-output a[download]", swapped)
            assert read_indexed_artwork(swapped.read_bytes()) == expected_swap

            page.locator("#native-palette-join-sources input[type=file]").set_input_files(
                [str(swatch), str(photo)])
            picture = page.locator("#native-palette-join-picture input").first
            expect(picture).to_have_value("1: farben.bmp", timeout=30000)
            picture.click(no_wait_after=True)
            selected = page.locator("#native-palette-join-picture").get_by_role("option", name=re.compile(r"2:\s*bild\.bmp"))
            expect(selected).to_be_visible(timeout=12000)
            selected.click(no_wait_after=True)
            expect(picture).to_have_value("2: bild.bmp", timeout=30000)
            page.locator("#native-palette-join-button").click()
            join_caption = page.locator("#native-palette-join-status textarea, #native-palette-join-status input")
            expect(join_caption).to_have_value(re.compile("6 Palettenplätze aus 2 Bildern; Bilddaten aus Datei 2"),
                                              timeout=30000)
            joined = out / "studio-verbunden.bmp"
            download("#native-palette-join-output a[download]", joined)
            assert read_indexed_artwork(joined.read_bytes()) == expected_join

            value("native-palette-swap-second", 255)
            page.locator("#native-palette-swap-button").click()
            expect(caption).to_have_value(re.compile("Kein BMP erzeugt: Palettenplätze"), timeout=30000)
            expect(page.locator("#native-palette-swap-output a[download]")).to_have_count(0)
            page.set_viewport_size({"width": 390, "height": 844})
            button = page.locator("#native-palette-join-button")
            button.scroll_into_view_if_needed()
            assert button.evaluate("(button) => {const r=button.getBoundingClientRect(); "
                                   "return r.left >= 0 && r.right <= innerWidth;}")
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator("#studio-project-save").click()
            saved = out / "unchanged-lighthouse.studio.json"
            download("#studio-project-download a[download]", saved)
            assert parse_studio_project(saved.read_text()) == parse_studio_project(lighthouse.read_text())
            assert photo.read_bytes() == PHOTO.bmp() and swatch.read_bytes() == SWATCHES.bmp()
            (out / "indexed-palette-proof.json").write_text(json.dumps({
                "passed": True, "same_indices_and_palette_as_scummc": True,
                "swap_sha256": sha256(swapped.read_bytes()).hexdigest(),
                "join_sha256": sha256(joined.read_bytes()).hexdigest(),
                "project_changed": False, "source_changed": False,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(out / "indexed-palette-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_PALETTE_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_PALETTE_EVIDENCE"]),
        os.environ.get("ADVENTURE_STUDIO_IMGREMAP"), os.environ.get("ADVENTURE_STUDIO_PALCAT"),
        Path(os.environ["ADVENTURE_STUDIO_PALETTE_NATIVE_REFERENCE"])
        if "ADVENTURE_STUDIO_PALETTE_NATIVE_REFERENCE" in os.environ else None)
