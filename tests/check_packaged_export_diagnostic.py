"""Check missing compiler guidance and successful retry in the installed Studio."""
import json
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright
from gradio_browser_v6_costume_preload import download, open_project


def run(source, output):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        open_project(page, source, False)
        accordion = page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True)
        field = page.locator("#studio-scummc-path textarea, #studio-scummc-path input")
        accordion.click()
        expect(field).to_be_visible(timeout=60000)
        original = field.input_value()
        assert original.endswith("scummc-v6-walkbox-cost-abi2")
        field.fill("/no-installed-scummc-profile")
        field.press("Tab")
        page.locator("#native-game-export-button").click()
        explanation = page.get_by_text("Nativer SCUMM-Export fehlgeschlagen: ScummC directory needs examples/road/common.scc", exact=True)
        expect(explanation).to_be_visible(timeout=60000)
        expect(page.locator("#native-game-export-file a[download]")).to_have_count(0)
        page.screenshot(path=str(output / "missing-scummc-profile.png"))
        field.fill(original)
        field.press("Tab")
        download(page, "native-game-export-button", "native-game-export-file", output / "recovered.zip")
        (output / "browser-build-diagnostics.json").write_text(json.dumps({
            "missing_scummc_toolchain_identified": True,
            "no_download_after_failure": True, "download_after_restoring_path": True
        }, indent=2) + "\n")
        browser.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
