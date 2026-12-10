"""Probe the ordinary browser on the installed wheel and play its exact export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from examples.build_station import EXAMPLE, author_project


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("station-existing.studio.json", "station-saved.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    assert source.read_bytes() == saved.read_bytes()
                archive = output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert archive.read_bytes() == (output / "adventure-desktop.zip").read_bytes()
    with ZipFile(archive) as linked:
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "packaged-studio-browser.json").write_text(json.dumps({
        "passed": True, "desktop_mobile_byte_identical": True, "open_and_save_unchanged": True,
        "saved_sha256": digest(saved), "archive_sha256": digest(archive), "linked_sha256": hashes,
    }, indent=2) + "\n")


def native(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((authored / "packaged-studio-browser.json").read_text())
    archive, saved = authored / "adventure.zip", authored / "station-saved.studio.json"
    assert report["passed"] and report["desktop_mobile_byte_identical"] and report["open_and_save_unchanged"]
    assert digest(saved) == report["saved_sha256"] and digest(archive) == report["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("project.json", "story.json", "game-goal.json", "tentacle.000", "tentacle.001"):
            (game / name).write_bytes(linked.read(name))
    for name, value in report["linked_sha256"].items():
        assert digest(game / name) == value
    proof = play_station(game, output / "playable-game", game / "project.json")
    assert proof["passed"] and proof["native_both_endings_same_visible_consequence"]
    assert proof["native_checkpoint_unchanged"]
    (output / "packaged-studio-native.json").write_text(json.dumps({
        **report, "checkpoint_unchanged": True, "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
