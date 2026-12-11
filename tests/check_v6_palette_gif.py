"""Prove first-frame GIF compatibility through the ordinary palette tool."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from PIL import Image

from adventure_studio.studio_indexed_palette import read_indexed_artwork
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download


def run(evidence, output, native):
    output.mkdir(parents=True, exist_ok=True)
    file = output / "lighthouse.studio.json"
    with ZipFile(evidence) as archive:
        file.write_bytes(archive.read("reused.studio.json"))
    source = output / "first-frame.gif"
    with ZipFile(native) as archive:
        original = archive.read("first-frame.gif")
        source.write_bytes(original)
        cli = read_indexed_artwork(archive.read("first-frame.gif.map"))
    assert sha256(original).hexdigest() == "030c09e7c7482a60ace08948a7d154a4f06b66301591b3cf49a13e7e1923c074"
    with Image.open(source) as image:
        palette = image.getpalette()
        expected_rgb = image.convert("RGB").tobytes()
    expected_palette = [tuple(palette[i:i+3]) for i in range(0, len(palette), 3)]
    expected_palette[1], expected_palette[2] = expected_palette[2], expected_palette[1]
    assert cli.preview().tobytes() != expected_rgb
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
                page.locator("#native-palette-swap-source input[type=file]").set_input_files(str(source))
                for box_id, slot in (("native-palette-swap-first", "1"), ("native-palette-swap-second", "2")):
                    box = page.locator(f"#{box_id} input")
                    box.fill(slot)
                    box.press("Tab")
                bmp = output / f"tausch-{width}.bmp"
                download(page, "native-palette-swap-button", "native-palette-swap-output", bmp)
                result = read_indexed_artwork(bmp.read_bytes())
                assert (result.width, result.height, result.indices) == (cli.width, cli.height, cli.indices)
                assert result.palette == tuple(expected_palette)
                assert result.preview().tobytes() == expected_rgb
                save = output / f"unchanged-{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", save)
                assert parse_studio_project(save.read_text()) == parse_studio_project(file.read_text())
                assert source.read_bytes() == original
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    artifact = (output / "tausch-430.bmp").read_bytes()
    assert artifact == (output / "tausch-1440.bmp").read_bytes()
    (output / "indexed-palette-gif-proof.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "equals_scummc_indices": True, "preserves_original_rgb_instead_of_scummc_palette_corruption": True,
        "originals_and_project_unchanged": True, "bmp_sha256": sha256(artifact).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
