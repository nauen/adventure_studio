"""Author the scene's screen geometry in the ordinary Studio and reopen on mobile."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ROOM, OBJECT, VERB = "Harbor", "Door", "Push"
UPPER, LOWER = 16, 136
BOUNDS = (UPPER, LOWER)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, OBJECT, VERB, "Warten", None, None, None, 6)
    raw = set_sequence_skippable(raw, f"{ROOM}|{OBJECT}|{VERB}", True)
    for verb, kind in (("Pull", "Menüsatz merken"), ("Close", "Menüsatz zurückholen")):
        raw = append_sequence_step(raw, ROOM, OBJECT, verb, kind, None, None, None, 12,
                                   snapshot_verbs=("Give",))
    return story, raw


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    seed_path, saved, archive = (output / name for name in (
        "seed.studio.json", "playfield.studio.json", "adventure.zip"))
    story, raw = seed()
    seed_path.write_text(canonical_studio_project(story, raw))
    before = parse_document(raw)
    expected = replace(before, interaction_sequences=tuple(
        replace(seq, playfield_bounds=BOUNDS)
        if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, OBJECT, VERB) else seq
        for seq in before.interaction_sequences))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, seed_path), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", OBJECT)
                select(page, "native-condition-sequence", f"{ROOM} / {OBJECT} / {VERB} [sonst/immer]")
                button = page.locator("#native-playfield-save")
                upper, lower = (page.locator(f"#native-playfield-{edge} input") for edge in ("top", "bottom"))
                expect(page.locator("#native-playfield-variant")).to_contain_text(f"{ROOM} / {OBJECT} / {VERB}")
                expect(button).to_be_enabled()
                if width == 1440:
                    expect(upper).to_have_value("")
                    expect(lower).to_have_value("")
                    upper.fill(str(UPPER))
                    lower.fill(str(LOWER))
                    lower.press("Tab")
                    button.click()
                    expect(report).to_have_value("Spielbild gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                expect(upper).to_have_value(str(UPPER))
                expect(lower).to_have_value(str(LOWER))
                if width == 430 and not author_only:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    reopened_story, reopened_raw = parse_studio_project(saved.read_text())
    assert reopened_story == story and parse_document(reopened_raw) == expected
    if author_only:
        return
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == expected
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in
                  ("tentacle.000", "tentacle.001", "project.json")}
    (output / "browser-playfield-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
