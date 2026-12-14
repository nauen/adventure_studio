"""Check a folder-sized palette swap from the regular Studio art tool."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_indexed_palette import IndexedArtwork, read_indexed_artwork
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download
from test_studio_indexed_palette import PHOTO


def run(evidence, output, imgremap):
    output.mkdir(parents=True, exist_ok=True)
    file = output / "lighthouse.studio.json"
    with ZipFile(evidence) as archive:
        file.write_bytes(archive.read("reused.studio.json"))
    sources = (output / "first" / "Schild.bmp", output / "second" / "Schild.bmp")
    other = IndexedArtwork(2, 1, (PHOTO.palette[2], PHOTO.palette[3], PHOTO.palette[0]), bytes((2, 1)))
    original = PHOTO.bmp(), other.bmp()
    for path, data in zip(sources, original, strict=True):
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    subprocess.run([imgremap, "-from", "1", "-to", "2", *map(str, sources)], check=True)
    expected = [read_indexed_artwork(path.with_suffix(".bmp.map").read_bytes()) for path in sources]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width in (1440, 430):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(file))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                page.get_by_text("Indizierte Bildpaletten bearbeiten", exact=True).click()
                page.locator("#native-palette-swap-source input[type=file]").set_input_files(list(map(str, sources)))
                for box_id, slot in (("native-palette-swap-first", "1"), ("native-palette-swap-second", "2")):
                    box = page.locator(f"#{box_id} input")
                    box.fill(slot)
                    box.press("Tab")
                archive = output / f"tausch-{width}.zip"
                download(page, "native-palette-swap-button", "native-palette-swap-output", archive)
                expect(page.locator("#native-palette-swap-status :is(input,textarea)").first).to_have_value(
                    "Plätze 1 und 2 in 2 Bildern getauscht. Die sichtbaren Farben sind unverändert; die Vorschau zeigt das erste Bild.")
                with ZipFile(archive) as zip_out:
                    assert zip_out.namelist() == ["1-Schild.bmp", "2-Schild.bmp"]
                    assert [read_indexed_artwork(zip_out.read(name)) for name in zip_out.namelist()] == expected
                save = output / f"unchanged-{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", save)
                assert parse_studio_project(save.read_text()) == parse_studio_project(file.read_text())
                assert tuple(path.read_bytes() for path in sources) == original
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    artifact = (output / "tausch-430.zip").read_bytes()
    assert artifact == (output / "tausch-1440.zip").read_bytes()
    (output / "indexed-palette-batch-proof.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "equals_scummc_all_indices_and_palettes": True,
        "originals_and_project_unchanged": True, "archive_sha256": sha256(artifact).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
