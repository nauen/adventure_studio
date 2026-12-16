"""Author smooth palette transitions in the ordinary Lighthouse action editor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_palette_transition import ROOM_PALETTE_TRANSITION_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, select
from lighthouse_palette_transition_scenario import CAPTION, DURATION, OBJECT, ROOM, TARGET_NAME, VERB, fixture


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = fixture()
    seed, saved, desktop, mobile = (output / name for name in
                                    ("seed.studio.json", "palette-transition.studio.json", "desktop.zip", "adventure.zip"))
    seed.write_text(canonical_studio_project(story, raw))

    def verify(native):
        project = parse_document(native)
        steps, = (s.steps for s in project.interaction_sequences
                  if (s.room, s.hotspot_id, s.verb) == (ROOM, OBJECT, VERB))
        assert steps == expected

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                     executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if not tab.is_visible():
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", OBJECT)
                select(page, "native-condition-sequence", CAPTION)
                listing = page.locator("#native-action-steps textarea")
                if width == 1440:
                    for i, title in ((1, TARGET_NAME), (3, "Grundpalette")):
                        select(page, "native-action-step-pick", f"{i}. Raumpalette: {title}")
                        menu = page.locator("#native-action-kind [role=combobox]")
                        menu.click()
                        menu.fill(ROOM_PALETTE_TRANSITION_KIND)
                        menu.press("ArrowDown")
                        page.get_by_role("option", name=ROOM_PALETTE_TRANSITION_KIND, exact=True).click()
                        select(page, "native-action-target", f"Palette: {title}" if i == 1 else title)
                        for control, value in (("native-action-x", 6), ("native-action-y", 6),
                                               ("native-action-amount", DURATION)):
                            field = page.locator(f"#{control} input")
                            expect(field).to_be_visible()
                            field.fill(str(value))
                            field.press("Tab")
                        page.locator("#native-action-replace").click()
                        expect(listing).to_have_value(re.compile(
                            rf"^{i}\. .*{re.escape(title)}.*6.*{DURATION}", re.M))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, native = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(native)
                else:
                    for i, title in ((1, TARGET_NAME), (3, "Grundpalette")):
                        expect(listing).to_have_value(re.compile(
                            rf"^{i}\. .*{re.escape(title)}.*6.*{DURATION}", re.M))
                if not author_only:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    if author_only:
        return
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as archive:
        verify(archive.read("project.json").decode())
        linked = {name: sha256(archive.read(name)).hexdigest() for name in
                  ("tentacle.000", "tentacle.001", "project.json")}
    (output / "browser-palette-transition.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": linked,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
