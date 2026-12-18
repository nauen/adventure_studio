"""Check missing compiler guidance and successful retry in the installed Studio."""
import json
import re
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab


def run(source, output):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        page.goto('http://127.0.0.1:7860/', wait_until='domcontentloaded')
        page.locator('#studio-project-file input[type=file]').set_input_files(str(source))
        expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen', timeout=60000)
        select_studio_tab(page, 'Native Interaktionsabläufe')
        expect(page.locator('#native-project-report textarea, #native-project-report input')).to_have_value(
            re.compile('Story, Actors, Costumes und Interaktionen gemeinsam geladen'), timeout=60000)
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
