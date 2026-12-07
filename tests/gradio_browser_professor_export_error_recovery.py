"""Distributionsdiagnose: fehlgeschlagener Export darf keinen alten Download zeigen."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright

SOURCE = "professor-marked-voice.studio.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def export_and_reject_invalid_profile(browser, source, destination, width):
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
        page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
        compiler = page.locator("#studio-scummc-path textarea, #studio-scummc-path input").first
        expect(compiler).to_be_visible(timeout=30000)
        good_profile = compiler.input_value()
        assert good_profile
        page.locator("#native-game-export-button").click(no_wait_after=True)
        link = page.locator("#native-game-export-file a[download]").first
        expect(link).to_be_visible(timeout=240000)
        with page.expect_download() as downloaded:
            link.click(no_wait_after=True)
        downloaded.value.save_as(str(destination))
        # Challenge with a genuinely absent local compiler path. Failure must
        # not leave the previous successful download looking like this result.
        invalid = "/tmp/adventure-studio-no-compiler-for-acceptance"
        compiler.fill(invalid)
        compiler.press("Tab")
        expect(compiler).to_have_value(invalid)
        page.locator("#native-game-export-button").click(no_wait_after=True)
        message = page.get_by_text(re.compile("Nativer SCUMM-Export fehlgeschlagen:"))
        expect(message.first).to_be_visible(timeout=30000)
        expect(link).not_to_be_visible(timeout=5000)
        compiler.fill(good_profile)
        compiler.press("Tab")
        page.locator("#native-game-export-button").click(no_wait_after=True)
        expect(link).to_be_visible(timeout=240000)
        with page.expect_download() as downloaded:
            link.click(no_wait_after=True)
        recovered = destination.with_name("recovered.zip")
        downloaded.value.save_as(str(recovered))
        assert destination.read_bytes() == recovered.read_bytes()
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
    assert not Path("/tmp/adventure-studio-no-compiler-for-acceptance").exists()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            export_and_reject_invalid_profile(browser, source, output / "initial.zip", 1440)
        finally:
            browser.close()
    assert digest(source) == source_report["studio_sha256"]
    (output / "profile-error-recovery.json").write_text(json.dumps({
        "passed": True, "saved_sha256": digest(source),
        "recovered_sha256": digest(output / "recovered.zip"),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
