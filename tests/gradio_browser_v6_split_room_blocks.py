"""Download exact standalone native room blocks in the normal inspector."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright

from gradio_browser_v6_costume_preload import download, select


def run(output, reference):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((reference / "split-rooms.json").read_text())
    archive = reference / "normal.zip"
    assert metadata["passed"] and metadata["native_debug_not_playable"]
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]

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
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                more = page.get_by_role("button", name="More tabs", exact=True)
                expect(tab.or_(more).first).to_be_visible()
                if tab.is_visible():
                    tab.click()
                else:
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(tab).to_have_attribute("aria-selected", "true")
                upload = page.locator("#native-export-inspect-source")
                upload.locator('input[type="file"]').set_input_files(str(archive))
                expect(upload.get_by_text(archive.name, exact=False).first).to_be_visible()
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile(r"5 Räume"))
                button = page.locator("#native-export-inspect-room-block")
                link = page.locator("#native-export-inspect-room-file a[download]").first
                expect(button).to_be_disabled()
                for label, filename in (("Raum 4 (Service)", "tentacle-004.lflf"),
                                        ("Raum 2 (ResRoom)", "tentacle-002.lflf")):
                    select(page, "native-export-inspect-room", label)
                    expect(link).to_be_hidden()
                    expect(button).to_be_enabled()
                    target = output / f"{width}-{filename}"
                    download(page, "native-export-inspect-room-block", "native-export-inspect-room-file", target)
                    assert target.read_bytes() == (reference / "sld" / filename).read_bytes()
                    assert sha256(target.read_bytes()).hexdigest() == metadata["rooms"][filename]["sha256"]
                select(page, "native-export-inspect-room", "Alle Räume")
                expect(button).to_be_disabled()
                expect(link).to_be_hidden()
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    (output / "browser-room-blocks.json").write_text(json.dumps({
        "passed": True, "rooms": {filename: metadata["rooms"][filename] for filename in
                                  ("tentacle-004.lflf", "tentacle-002.lflf")},
        "mobile_identical_to_desktop_and_linker": True,
        "archive_sha256": metadata["archive_sha256"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
