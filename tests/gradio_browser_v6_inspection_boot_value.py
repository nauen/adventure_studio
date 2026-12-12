"""Preset a native test-only start value in the normal Studio, not in project data."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

VALUE, START = "Pressure", -17
ROOM, PANEL = "Service", "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Spielvariable ändern",
                               None, None, "var:" + VALUE, 1)
    return story, raw


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "start.studio.json"
    story, raw = fixture()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width in (1440, 430):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                select(page, "native-inspection-value", VALUE)
                boot = page.locator("#native-inspection-boot-number").get_by_role("spinbutton")
                expect(boot).not_to_be_visible()
                if width == 1440:
                    download(page, "native-game-export-button", "native-game-export-file", output / "normal-before.zip")
                select(page, "native-inspection-boot-variable", VALUE)
                expect(boot).to_be_visible()
                boot.fill(str(START))
                boot.press("Tab")
                bounds = boot.bounding_box()
                assert bounds and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                download(page, "native-inspection-build", "native-inspection-file", output / f"diagnostic-{width}.zip")
                if width == 1440:
                    # Identical exports can reuse Gradio's content-addressed URL.
                    old_output = page.locator("#native-game-export-file")
                    old_output.get_by_role("button", name="Clear", exact=True).click()
                    expect(old_output.locator("a[download]")).to_have_count(0)
                download(page, "native-game-export-button", "native-game-export-file", output / f"normal-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert ((output / "normal-1440.zip").read_bytes() == (output / "normal-430.zip").read_bytes()
            == (output / "normal-before.zip").read_bytes())
    with ZipFile(output / "normal-430.zip") as original:
        original_manifest = original.read("project.json")
        assert b"--boot-param" not in original.read("README.txt")
    for width in (1440, 430):
        with ZipFile(output / f"diagnostic-{width}.zip") as test:
            readme = test.read("README.txt").decode()
            assert f"Teststartwert: {VALUE} = {START}" in readme
            assert f"--boot-param={START}" in readme
            assert test.read("project.json") == original_manifest


if __name__ == "__main__":
    run(Path(sys.argv[1]))
