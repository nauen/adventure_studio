"""Author and reopen camera bounds independently from the player's walkboxes."""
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
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, set_sequence_skippable,
)
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ROOM, DOOR = "Harbor", "Door"
PULL, PUSH = (ROOM, DOOR, "Pull"), (ROOM, DOOR, "Push")
BOUND, RELEASE = "Kamerabereich begrenzen", "Kamerabereich freigeben"
LEFT, RIGHT = 224, 384


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed = output / "seed.studio.json"
    saved = output / "lighthouse-camera-bounds.studio.json"
    archive = output / "adventure.zip"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, *PULL, "Kamera direkt setzen", None, None, None, 1, x=320)
    raw = append_sequence_step(raw, *PULL, "Warten", None, None, None, 3)
    seed.write_text(canonical_studio_project(story, raw))
    expected = append_sequence_step(raw, *PULL, BOUND, None, None, None, None, x=LEFT, y=RIGHT)
    expected = append_sequence_step(expected, *PULL, "Kamera folgt Spielfigur", None, None, None, 1)
    expected = set_sequence_skippable(expected, "|".join(PULL), True)
    expected = append_sequence_step(expected, *PUSH, RELEASE, None, None, None, None)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width, source in ((1440, seed), (430, saved)):
                if page is not None:
                    page.context.close()
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", DOOR)
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Pull [sonst/immer]")
                steps = page.locator("#native-action-steps textarea")
                left, right = (page.locator(f"#native-action-{axis} input") for axis in ("x", "y"))
                summary = f"{BOUND}: X {LEFT} bis {RIGHT}"
                if width == 1440:
                    select(page, "native-action-kind", BOUND)
                    expect(left).to_have_accessible_name("Linke Kameragrenze (X)")
                    expect(right).to_have_accessible_name("Rechte Kameragrenze (X)")
                    for field, value in ((left, LEFT), (right, RIGHT)):
                        field.fill(str(value))
                        field.press("Tab")
                        expect(field).to_have_value(str(value))
                    page.locator("#native-action-add-selected").click()
                    expect(steps).to_have_value(re.compile(re.escape(summary)))
                    select(page, "native-action-kind", "Kamera folgt Spielfigur")
                    page.locator("#native-action-add-selected").click()
                    expect(steps).to_have_value(re.compile("Kamera folgt Spielfigur"))
                    page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True).check()
                    page.get_by_role("button", name="Skip-Einstellung speichern").click()
                    expect(report).to_have_value("Escape-Überspringen gespeichert")
                    select(page, "native-action-verb", "Push")
                    select(page, "native-action-kind", RELEASE)
                    expect(left).to_be_hidden()
                    expect(right).to_be_hidden()
                    page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Push [sonst/immer]")
                    expect(steps).to_have_value(re.compile(re.escape(RELEASE)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native) == parse_document(expected)
                else:
                    select(page, "native-action-step-pick", "3. " + summary)
                    expect(left).to_have_value(str(LEFT))
                    expect(right).to_have_value(str(RIGHT))
                    expect(page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)).to_be_checked()
                    select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / Push [sonst/immer]")
                    expect(steps).to_have_value(re.compile(re.escape(RELEASE)))
                    download(page, "native-game-export-button", "native-game-export-file", archive)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {f: sha256(linked.read(f)).hexdigest() for f in ("tentacle.000", "tentacle.001")}
    (output / "browser-camera-bounds.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
