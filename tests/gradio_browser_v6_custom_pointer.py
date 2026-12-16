"""Create, persist and play the normal Studio project pointer from two browsers."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import TimeoutError, expect, sync_playwright
from adventure_studio.scumm_cursor import import_cursor_png
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download

ANCHOR = (9, 5)


def run(output):
    output.mkdir()
    with TemporaryDirectory() as work:
        source = output / "station-existing.studio.json"
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    first = parse_document(raw).rooms[0]
    png_path = output / "pointer.png"
    img = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            if 2 <= x < 6 and 2 <= y < 9:
                img.putpixel((x, y), (*first.palette[11], 255))
            elif 9 <= x < 14 and 9 <= y < 14:
                img.putpixel((x, y), (*first.palette[4], 255))
    img.save(png_path)
    expected = import_cursor_png(png_path, first.palette, *ANCHOR)
    authored = output / "desktop.studio.json"
    files = ("project.json", "tentacle.000", "tentacle.001")
    hashes = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=25000)
        for width, label in ((1440, "desktop"), (390, "mobile")):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(45000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source if width == 1440 else authored))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            field = page.locator("#studio-pointer-status textarea, #studio-pointer-status input")
            preview = page.locator("#studio-pointer-preview img")
            if width == 1440:
                expect(field).to_have_value("Standardzeiger aktiv.")
                page.locator("#studio-pointer-png input[type=file]").set_input_files(str(png_path))
                expect(preview).to_be_visible()
                box = preview.bounding_box()
                preview.click(position={"x": box["width"] * (ANCHOR[0] + .5) / img.width,
                                        "y": box["height"] * (ANCHOR[1] + .5) / img.height})
                expect(page.locator("#studio-pointer-x input")).to_have_value(str(ANCHOR[0]))
                expect(page.locator("#studio-pointer-y input")).to_have_value(str(ANCHOR[1]))
                page.locator("#studio-pointer-save").click()
            expect(field).to_have_value("Eigener Mauszeiger gespeichert.")
            for axis, coord in zip(("x", "y"), ANCHOR):
                expect(page.locator(f"#studio-pointer-{axis} input")).to_have_value(str(coord))
            # Saved previews use a lazy image; opening a project leaves this section below the fold on mobile.
            page.locator("#studio-pointer-preview").evaluate("(section) => section.scrollIntoView({block: 'center'})")
            try:
                expect(preview).to_be_visible()
                page.wait_for_function(
                    "() => document.querySelector('#studio-pointer-preview img')?.naturalWidth > 0"
                )
            except (AssertionError, TimeoutError):
                page.screenshot(path=str(output / f"{label}-pointer-unavailable.png"))
                raise
            project = output / f"{label}.studio.json"
            download(page, "studio-project-save", "studio-project-download", project)
            got_story, got_raw = parse_studio_project(project.read_text())
            got = parse_document(got_raw)
            from dataclasses import replace
            assert got_story == story and got == replace(parse_document(raw), cursor_appearance=expected)
            if width < 400:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            archive = output / f"{label}.zip"
            download(page, "native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()).cursor_appearance == expected
                hashes.append([sha256(linked.read(f)).hexdigest() for f in files])
            page.context.close()
        browser.close()
    assert hashes[0] == hashes[1]
    assert authored.read_bytes() == (output / "mobile.studio.json").read_bytes()
    assert (output / "desktop.zip").read_bytes() == (output / "mobile.zip").read_bytes()
    (output / "browser-pointer.json").write_text(json.dumps({
        "linked_sha256": dict(zip(files, hashes[0])), "project_sha256": sha256(authored.read_bytes()).hexdigest(),
        "archive_sha256": sha256((output / "desktop.zip").read_bytes()).hexdigest(), "anchor": ANCHOR,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
