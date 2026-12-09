"""Author a transparent overlay in the normal editor; reopen the same game at 430 px."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND, ScreenOverlayStep
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select

ROOM, DOOR, VERB = "Harbor", "Door", "Push"
X, Y, SIZE, SECONDS = 60, 40, 16, 5
RGB = 211, 210, 198
PNG_NAME = "messgeraet.png"
LINKED = "tentacle.000", "tentacle.001", "project.json"


def mask():
    return [x < y and not (4 <= x < 8 and 9 <= y < 13)
            for y in range(SIZE) for x in range(SIZE)]


def verify(raw):
    native = parse_document(raw)
    sequence, = (seq for seq in native.interaction_sequences
                 if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, DOOR, VERB))
    pause, step = sequence.steps
    assert pause.seconds == 1 and isinstance(step, ScreenOverlayStep) and sequence.skippable
    assert (step.x, step.y, step.width, step.height, step.seconds, step.label) == (
        X, Y, SIZE, SIZE, SECONDS, PNG_NAME)
    assert [a >= 128 for a in step.rgba[3::4]] == mask()
    return native


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "overlay.studio.json", "desktop.zip", "adventure.zip")
    )
    png = output / PNG_NAME
    art = Image.new("RGBA", (SIZE, SIZE))
    art.putdata([(*RGB, 255) if opaque else (0, 0, 0, 0) for opaque in mask()])
    art.save(png)
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, original = parse_studio_project(seed.read_text())
    # Escape behavior belongs to the existing scene, independent of the graphic.
    raw = append_sequence_step(original, ROOM, DOOR, VERB, "Warten", None, None, None, 1)
    raw = set_sequence_skippable(raw, f"{ROOM}|{DOOR}|{VERB}", True)
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                    executable_path=os.environ.get("TEST_CHROME_PATH"),
                                    args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed, desktop), (430, saved, mobile)):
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
                expect(native).to_have_attribute("aria-selected", "true")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(report).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", DOOR)
                position = {f"#native-action-{axis} input": str(value)
                            for axis, value in (("x", X), ("y", Y), ("amount", SECONDS))}
                if width == 1440:
                    select(page, "native-action-verb", VERB)
                    combo = page.locator("#native-action-kind [role=combobox]")
                    combo.click()
                    combo.fill(SCREEN_OVERLAY_KIND)
                    combo.press("ArrowDown")
                    page.get_by_role("option", name=SCREEN_OVERLAY_KIND, exact=True).click()
                    for selector, value in position.items():
                        field = page.locator(selector)
                        expect(field).to_be_visible()
                        field.fill(value)
                    page.locator("#native-overlay-file input[type=file]").set_input_files(str(png))
                    expect(page.locator("#native-overlay-file")).to_contain_text(PNG_NAME)
                    page.locator("#native-action-add").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(re.escape(SCREEN_OVERLAY_KIND)))
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / {VERB} [sonst/immer]")
                select(page, "native-action-step-pick", f"2. {SCREEN_OVERLAY_KIND}: {PNG_NAME}, {SECONDS} s bei ({X}, {Y})")
                name = page.locator("#native-overlay-name :is(input,textarea)")
                expect(name).to_have_value(PNG_NAME)
                for selector, value in position.items():
                    field = page.locator(selector)
                    expect(field).to_have_value(value)
                    bounds = field.bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
                skip = page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)
                expect(skip).to_be_checked()
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and verify(raw).rooms == parse_document(original).rooms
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
    with ZipFile(mobile) as linked:
        verify(linked.read("project.json").decode())
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
    (output / "browser-overlay-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
