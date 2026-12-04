"""Export named indexed frame files directly from the real Studio workspace."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_indexed_palette import read_indexed_artwork
from adventure_studio.studio_project import parse_studio_project
from test_studio_indexed_palette import PHOTO, SWATCHES


def run(lighthouse, out, imgsplit):
    out.mkdir(parents=True, exist_ok=True)
    photo, swatch = out / "bild.bmp", out / "farben.bmp"
    photo.write_bytes(PHOTO.bmp())
    swatch.write_bytes(SWATCHES.bmp())
    native_dir = out / "original-scummc"
    native_dir.mkdir(exist_ok=True)
    subprocess.run([imgsplit, "-dw", "1", "-dh", "1", "-outbase", "pose",
                    "-outfmt", "%s-%03d.bmp", photo, swatch], cwd=native_dir, check=True)
    expected = {p.name: read_indexed_artwork(p.read_bytes()) for p in sorted(native_dir.glob("*.bmp"))}
    assert len(expected) == 8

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
            page.get_by_text("Indizierte Sprite-Bögen in BMPs zerlegen", exact=True).click(no_wait_after=True)
            upload = page.locator("#native-tiles-sources input[type=file]")
            action = page.locator("#native-tiles-build")
            status = page.locator("#native-tiles-status textarea, #native-tiles-status input")
            expect(page.locator("#native-tiles-sources")).to_be_visible(timeout=30000)
            upload.set_input_files([str(photo), str(swatch)])

            def value(id_, value):
                control = page.locator(f"#{id_} input, #{id_} textarea").first
                control.fill(str(value))
                control.press("Tab")
                expect(control).to_have_value(str(value))

            def download(selector, path):
                link = page.locator(selector).first
                expect(link).to_be_visible(timeout=60000)
                with page.expect_download(timeout=60000) as artifact:
                    link.click()
                artifact.value.save_as(str(path))

            value("native-tiles-width", 1)
            value("native-tiles-height", 1)
            value("native-tiles-prefix", "pose")
            value("native-tiles-pattern", "{name}-{n:03d}.bmp")
            action.click()
            expect(status).to_have_value(re.compile("8 BMP-Kacheln; 0 Randfelder"), timeout=30000)
            complete = out / "studio-multiple-sheets.zip"
            download("#native-tiles-download a[download]", complete)
            with ZipFile(complete) as bundled:
                assert bundled.namelist() == list(expected)
                assert {name: read_indexed_artwork(bundled.read(name)) for name in bundled.namelist()} == expected

            value("native-tiles-width", 2)
            value("native-tiles-height", 2)
            action.click()
            expect(status).to_have_value(re.compile("3 BMP-Kacheln; 2 Randfelder"), timeout=30000)
            partial = out / "studio-with-edge.zip"
            download("#native-tiles-download a[download]", partial)
            with ZipFile(partial) as bundled:
                tile = read_indexed_artwork(bundled.read("pose-001.bmp"))
                assert (tile.width, tile.height, tile.indices, tile.palette) == (1, 2, b"\x02\x01", PHOTO.palette)
            long_prefix = "Pose" * 24
            value("native-tiles-width", 100001)
            value("native-tiles-prefix", long_prefix)
            value("native-tiles-pattern", "{name}-{n:012d}.bmp")
            action.click()
            expect(status).to_have_value(re.compile("2 BMP-Kacheln; 2 Randfelder"), timeout=30000)
            wide = out / "studio-with-wide-grid.zip"
            download("#native-tiles-download a[download]", wide)
            with ZipFile(wide) as bundled:
                assert bundled.namelist() == [f"{long_prefix}-{n:012d}.bmp" for n in range(2)]
                assert tuple(read_indexed_artwork(bundled.read(name)) for name in bundled.namelist()) == (PHOTO, SWATCHES)
            value("native-tiles-pattern", "{name}.bmp")
            action.click()
            expect(status).to_have_value(re.compile("Kein Kachel-ZIP erzeugt: .*eigenen Dateinamen"),
                                         timeout=30000)
            expect(page.locator("#native-tiles-download a[download]")).to_have_count(0)
            page.set_viewport_size({"width": 390, "height": 844})
            action.scroll_into_view_if_needed()
            assert action.evaluate("(button) => {const r=button.getBoundingClientRect(); "
                                   "return r.left >= 0 && r.right <= innerWidth;}")
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator("#studio-project-save").click()
            saved = out / "unchanged-lighthouse.studio.json"
            download("#studio-project-download a[download]", saved)
            assert parse_studio_project(saved.read_text()) == parse_studio_project(lighthouse.read_text())
            assert photo.read_bytes() == PHOTO.bmp() and swatch.read_bytes() == SWATCHES.bmp()
            (out / "indexed-tiles-proof.json").write_text(json.dumps({
                "passed": True, "native_filenames_palettes_indices_match": True,
                "complete_zip_sha256": sha256(complete.read_bytes()).hexdigest(),
                "edge_zip_sha256": sha256(partial.read_bytes()).hexdigest(),
                "wide_grid_zip_sha256": sha256(wide.read_bytes()).hexdigest(), "project_changed": False,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(out / "indexed-tiles-failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_TILES_PROJECT"]),
        Path(os.environ["ADVENTURE_STUDIO_TILES_EVIDENCE"]), os.environ["ADVENTURE_STUDIO_IMGSPLIT"])
