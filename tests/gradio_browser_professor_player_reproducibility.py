"""Export one saved voiced project in two fresh standard author sessions."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

SOURCE = "professor-marked-voice.studio.json"
FILES = ("tentacle.000", "tentacle.001", "tentacle.sou")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def export(browser, source, destination, width):
    context = browser.new_context(viewport={"width": width, "height": 900}, accept_downloads=True)
    page = context.new_page()
    page.set_default_timeout(30000)
    try:
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
        page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
        expect(page.locator("#story-change-report textarea, #story-change-report input").first).to_have_value(
            "Gemeinsames Studio-Projekt geladen", timeout=60000)
        caption = "Native Interaktionsabläufe"
        tab = page.get_by_role("tab", name=caption, exact=True)
        more = page.get_by_role("button", name="More tabs", exact=True)
        expect(tab.or_(more).first).to_be_visible(timeout=60000)
        if tab.is_visible():
            tab.click(no_wait_after=True)
        else:
            more.click(no_wait_after=True)
            page.get_by_role("button", name=caption, exact=True).click(no_wait_after=True)
        expect(tab).to_have_attribute("aria-selected", "true")
        expect(page.locator("#native-project-report textarea, #native-project-report input").first).to_have_value(
            re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
        page.locator("#native-game-export-button").click(no_wait_after=True)
        link = page.locator("#native-game-export-file a[download]").first
        expect(link).to_be_visible(timeout=240000)
        with page.expect_download() as downloaded:
            link.click(no_wait_after=True)
        downloaded.value.save_as(str(destination))
    except Exception:
        page.screenshot(path=str(destination.with_suffix(".png")), timeout=10000)
        raise
    finally:
        context.close()


def run(inputs, output):
    output.mkdir(parents=True, exist_ok=True)
    source = inputs / SOURCE
    source_report = json.loads((inputs / "browser-professor-voice.json").read_text())
    assert source_report["passed"] and digest(source) == source_report["studio_sha256"]
    first, second = (output / name for name in ("desktop.zip", "mobile.zip"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            export(browser, source, first, 1440)
            export(browser, source, second, 390)
        finally:
            browser.close()
    assert first.read_bytes() == second.read_bytes(), "The same project and managed profile yielded different ZIPs"
    assert digest(source) == source_report["studio_sha256"]
    with ZipFile(first) as z:
        linked = {name: sha256(z.read(name)).hexdigest() for name in FILES}
    (output / "reproducibility.json").write_text(json.dumps({
        "passed": True, "saved_sha256": digest(source), "archive_sha256": digest(first),
        "linked_sha256": linked, "same_previous_native_files": linked == source_report["linked_sha256"],
        "viewports": [1440, 390],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
