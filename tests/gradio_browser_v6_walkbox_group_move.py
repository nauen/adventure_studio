"""Move one connected Lighthouse corridor via the regular room workspace."""
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_room_box_connections, author_room_walkbox
from examples.build_lighthouse import EXAMPLE, author_project

ROOM = "Workshop"


def run(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_lighthouse import await_walkbox_selection
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "moved.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = author_room_walkbox(raw, ROOM, 1, "56,80; 296,80; 296,145; 56,145")
    raw = author_room_walkbox(raw, ROOM, 2, "8,80; 56,80; 56,145; 8,145")
    raw = author_room_box_connections(raw, ROOM, "1-2")
    source.write_text(canonical_studio_project(story, raw))
    before = parse_document(raw)
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                select(page, "native-room", ROOM)
                await_walkbox_selection(page, ROOM, 1)
                corners = page.locator("#native-walkbox-corners textarea")
                if width == 1440:
                    expect(corners).to_have_value(re.compile(r"56,80"))
                    choices = page.locator("#native-walkbox-group")
                    preview = page.locator("#native-walkbox-group-preview")
                    apply = page.locator("#native-walkbox-group-apply")
                    undo = page.locator("#native-walkbox-history-undo")
                    redo = page.locator("#native-walkbox-history-redo")
                    for number in (1, 2):
                        choices.get_by_role("combobox").click()
                        choices.get_by_role("option", name=f"Laufbereich {number}", exact=True).click()
                    expect(choices.get_by_role("button", name=re.compile(r"^Remove "))).to_have_count(2)
                    x = page.locator("#native-walkbox-group-x input")
                    y = page.locator("#native-walkbox-group-y input")
                    x.fill("12")
                    y.fill("9")
                    y.press("Tab")
                    preview.click()
                    expect(apply).to_be_visible()
                    page.locator("#native-walkbox-group-image").scroll_into_view_if_needed()
                    expect(page.locator("#native-walkbox-group-image img").first).to_be_visible()
                    expect(corners).to_have_value(re.compile(r"56,80"))  # Review has not changed the project.
                    y.fill("10")
                    y.press("Tab")
                    expect(apply).not_to_be_visible()
                    preview.click()
                    expect(page.locator("#native-walkbox-group-summary")).to_contain_text("Y +10")
                    apply.click()
                    expect(corners).to_have_value(re.compile(r"68,90"))
                    expect(undo).to_be_enabled()
                    undo.click()
                    expect(corners).to_have_value(re.compile(r"56,80"))
                    redo.click()
                    expect(corners).to_have_value(re.compile(r"68,90"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    expect(corners).to_have_value(re.compile(r"68,90"))
                    expect(page.locator("#native-walkbox-group input")).to_be_enabled()
                if export:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    out_story, encoded = parse_studio_project(saved.read_text())
    assert out_story == story
    after = parse_document(encoded)
    for original, result in zip(before.rooms, after.rooms, strict=True):
        if original.name != ROOM:
            assert original == result
        else:
            assert original.box_routes == result.box_routes
            assert original.use_rules == result.use_rules
            assert tuple(tuple((x + 12, y + 10) for x, y in box.corners) for box in original.walkboxes) == tuple(
                box.corners for box in result.walkboxes)
    if export:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]), export=os.environ.get("CHECK_EDITOR_ONLY") != "1")
