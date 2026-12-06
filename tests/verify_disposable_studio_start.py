"""Fresh Dev Container smoke of the documented Studio start, not a Codespaces claim."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def run(fixture, output):
    output.mkdir(parents=True, exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    source = fixture / "lighthouse.studio.json"
    with ZipFile(fixture / "player.zip") as previous:
        expected = {name: sha256(previous.read(name)).hexdigest() for name in names}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            # Read the already-configured default without asking an author
            # to open the optional compiler settings.
            config = page.request.get("http://127.0.0.1:7860/config")
            assert config.ok
            compiler = next(item["props"]["value"] for item in config.json()["components"]
                            if item.get("props", {}).get("elem_id") == "studio-scummc-path")
            assert re.fullmatch(r".+/scummc-v6-walkbox-abi1", compiler)
            profile = Path(compiler) / ".adventure-studio-revision"
            assert profile.read_text().split() == ["2f61ce0f7b5051e920876dc4b71935dc99f38fff", "v6-walkbox-abi1"]
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen", timeout=60000)
            page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            page.locator("#native-game-export-button").click()
            download = page.locator("#native-game-export-file a[download]").first
            expect(download).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                download.click()
            archive = output / "adventure.zip"
            downloaded.value.save_as(str(archive))
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()

    with ZipFile(archive) as game:
        actual = {name: sha256(game.read(name)).hexdigest() for name in names}
    assert actual == expected
    (output / "disposable-start.json").write_text(json.dumps({
        "passed": True, "native_matches_previous_lighthouse": actual,
        "saved_project_sha256": sha256(source.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
