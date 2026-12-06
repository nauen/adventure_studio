"""Acceptance: change only the export audience, not the Lighthouse game."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from examples.build_lighthouse import EXAMPLE, author_project


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "lighthouse.studio.json"
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    initial = sha256(source.read_bytes()).hexdigest()

    with sync_playwright() as pw:
        expect.set_options(timeout=60000)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])

        def export(name, *, player):
            context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = context.new_page()
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                tab.click(no_wait_after=True)
                expect(tab).to_have_attribute("aria-selected", "true")
                choice = page.get_by_role("checkbox", name="Nur Spieldateien (ohne Projektdateien)")
                expect(choice).to_be_visible()
                expect(choice).not_to_be_checked()
                if player:
                    choice.check()
                    expect(choice).to_be_checked()
                page.locator("#native-game-export-button").click(no_wait_after=True)
                link = page.locator("#native-game-export-file a[download]").first
                expect(link).to_be_visible(timeout=240000)
                archive = output / name
                with page.expect_download() as downloaded:
                    link.click(no_wait_after=True)
                downloaded.value.save_as(str(archive))
                assert downloaded.value.suggested_filename == (
                    "adventure-spiel.zip" if player else "adventure.zip")
                return archive
            finally:
                context.close()

        development = export("development.zip", player=False)
        release_candidate = export("player.zip", player=True)
        repeated = export("player-repeat.zip", player=True)
        browser.close()

    with ZipFile(development) as reference, ZipFile(release_candidate) as player:
        original = set(reference.namelist())
        assert {"project.json", "story.json", "game-goal.json"} <= original
        expected = {"README.txt", "tentacle.000", "tentacle.001"} | ({"tentacle.sou"} & original)
        assert set(player.namelist()) == expected and len(player.namelist()) == len(expected)
        for file in expected - {"README.txt"}:
            assert player.read(file) == reference.read(file)
        assert b"temporary DOTT compatibility identity" in player.read("README.txt")
        linked = {file: sha256(player.read(file)).hexdigest() for file in sorted(expected - {"README.txt"})}
    assert repeated.read_bytes() == release_candidate.read_bytes()
    assert sha256(source.read_bytes()).hexdigest() == initial
    (output / "browser-lighthouse-player-package.json").write_text(json.dumps({
        "passed": True, "source_sha256": initial, "linked_sha256": linked,
        "player_zip_sha256": sha256(release_candidate.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
