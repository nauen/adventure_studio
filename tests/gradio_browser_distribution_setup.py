"""Fresh documented setup: open the unedited Lighthouse and export in Chrome."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project


def run(fixture: Path, output: Path) -> None:
    original = fixture.read_bytes()
    story, native = parse_studio_project(original.decode())
    assert native and story
    output.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(fixture))
            expect(page.locator("#story-change-report textarea, #story-change-report input")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60_000
            )
            page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            page.get_by_role("button", name="Natives SCUMM-ZIP bauen", exact=True).click()
            link = page.locator("#native-game-export-file a[download]")
            expect(link).to_be_visible(timeout=180_000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(output)
        except Exception:
            page.screenshot(path=output.with_suffix(".png"))
            raise
        finally:
            browser.close()

    assert fixture.read_bytes() == original
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        for name in ("tentacle.000", "tentacle.001", "project.json", "story.json"):
            assert archive.getinfo(name).file_size > 0, name
    print(f"input={sha256(original).hexdigest()} zip={sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
