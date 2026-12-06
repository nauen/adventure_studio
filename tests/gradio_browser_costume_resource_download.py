"""Contract: reuse the selected costume, with its exact colors, through the ordinary figures editor."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from PIL import Image

from adventure_studio.scumm_costume_view import costume_pictures, read_costume_picture, read_costume_palette
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


def run(output: Path):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, raw = parse_studio_project(source.read_text())
    costume = next(item for item in parse_document(raw).costumes if item.name == "StationPilotCostume")
    archives = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width in (390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(page.locator("#story-change-report input, #story-change-report textarea").first).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            if width == 390:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            select = page.locator("#native-costume-select")
            box = select.get_by_role("combobox")
            if box.input_value() != costume.name:
                box.click()
                select.get_by_role("option", name=costume.name, exact=True).click()
            expect(box).to_have_value(costume.name)
            page.locator("#native-costume-download-header input").check()
            prefix = page.locator("#native-costume-download-prefix input, #native-costume-download-prefix textarea").first
            expect(prefix).to_be_visible()
            prefix.fill("PILOT_")
            button = page.locator("#native-costume-resource-button")
            button.scroll_into_view_if_needed()
            assert button.bounding_box()["height"] >= (44 if width == 390 else 24)
            button.click()
            path = output / f"station-costume-{width}.zip"
            link = page.locator("#native-costume-resource-file a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))
            archives.append(path.read_bytes())
            with ZipFile(path) as archive:
                resource = archive.read(f"{costume.name}.cost")
                palette = read_costume_palette(archive.read(f"{costume.name}-Palette.bmp"))
                assert palette == costume.palette
                header = archive.read(f"{costume.name}.h").decode()
                assert "#define PILOT_walk 8" in header and "#define PILOT_gesture 24" in header
                frame = next(frame for frame in costume.frames if frame.id == "Pose0")
                expected = bytes(channel for index in frame.pixels for channel in (
                    (*palette[costume.palette_first + index], 255) if index else (0, 0, 0, 0)))
                original = Image.frombytes("RGBA", (frame.width, frame.height), expected)
                actual = [read_costume_picture(resource, *pair).preview(palette)
                          for pair in costume_pictures(resource)]
                assert any(image.size == original.size and image.tobytes() == original.tobytes()
                           for image in actual), "missing exact saved pose in native resource"
            page.locator("#studio-project-save").click()
            current = page.locator("#studio-project-download a[download]").first
            expect(current).to_be_visible()
            with page.expect_download() as downloaded:
                current.click()
            saved = output / f"station-after-standalone-costume-{width}.studio.json"
            downloaded.value.save_as(str(saved))
            actual_story, native = parse_studio_project(saved.read_text())
            assert actual_story == story and parse_document(native) == parse_document(raw)
            page.context.close()
        browser.close()
    assert archives[0] == archives[1]
    (output / "browser-costume-download.json").write_text(json.dumps({
        "passed": True, "costume": costume.name, "archive_sha256": sha256(archives[0]).hexdigest()
    }) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
