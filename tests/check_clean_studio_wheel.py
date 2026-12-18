"""Use the normal browser entry point of a checkout-independent installation."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from gradio_browser_v6_costume_preload import download, open_project


def run(source, output):
    output.mkdir(parents=True, exist_ok=True)
    desktop = output / "desktop.zip"
    mobile = output / "mobile.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, target in ((1440, desktop), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                download(page, "native-game-export-button", "native-game-export-file", target)
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(desktop) as archive:
        linked = {name: sha256(archive.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-wheel-export.json").write_text(json.dumps({
        "same_archive_at_both_widths": True, "authoring_viewports": [1440, 430],
        "archive_sha256": sha256(desktop.read_bytes()).hexdigest(),
        "linked_sha256": linked,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
