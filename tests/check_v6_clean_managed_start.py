"""Verify what a clean, normally started Studio can export, not its source CLI."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from examples.build_station import EXAMPLE, author_project


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    with sync_playwright() as pw:
        engine = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, output / "desktop.studio.json")):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                page.screenshot(path=str(output / f"studio-{width}.png"))
                saved = output / ("desktop.studio.json" if width == 1440 else "mobile.studio.json")
                download(page, "studio-project-save", "studio-project-download", saved)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert digest(output / "desktop.studio.json") == digest(output / "mobile.studio.json")


def native(output):
    from adventure_studio.scumm_station_probe import run
    from check_v6_named_native_inspection import extract

    desktop, mobile = output / "1440.zip", output / "430.zip"
    assert digest(desktop) == digest(mobile)
    game = extract(mobile, output / "unpacked-game")
    report = run(game, output / "scummvm", game / "project.json")
    assert report["passed"] and report["native_both_endings_same_visible_consequence"]
    assert report["native_checkpoint_unchanged"]
    (output / "clean-managed-studio.json").write_text(json.dumps({
        "archive_sha256": digest(mobile),
        "saved_project_sha256": digest(output / "mobile.studio.json"),
        "linked_sha256": {p.name: digest(p) for p in game.glob("tentacle.00?")},
        "both_endings_passed": True,
        "reference_checkpoint_unchanged": True,
    }, indent=2) + "\n")

if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
