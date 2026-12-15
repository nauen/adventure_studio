"""Build the separate Lighthouse recipe test game in the ordinary Studio."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed = output / "seed.studio.json"
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, entry in ((1440, seed), (430, output / "saved.studio.json")):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                    re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                control = page.locator("#native-inspection-recipe input")
                control.click()
                recipe = page.locator("#native-inspection-recipe").get_by_role("option").filter(has_text=" (Workshop)")
                expect(recipe).to_have_count(1)
                recipe.click()
                expect(page.locator("#native-inspection-value")).to_be_hidden()
                download(page, "native-inspection-build", "native-inspection-file", output / f"diagnostic-{width}.zip")
                download(page, "native-game-export-button", "native-game-export-file", output / f"normal-{width}.zip")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", output / "saved.studio.json")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "normal-1440.zip").read_bytes() == (output / "normal-430.zip").read_bytes()
    with ZipFile(output / "normal-430.zip") as normal, ZipFile(output / "diagnostic-430.zip") as test:
        assert normal.read("tentacle.001") != test.read("tentacle.001")
        assert normal.read("project.json") == test.read("project.json")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
