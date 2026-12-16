"""Author a captured game value through the ordinary named cue editor."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
CUE_TITLE = "Wartungsabfrage"
CAPTURE_STEP = "2. Spielvariable ProbeResult: Wert aus Spielvariable ProbeInput vom Ablaufstart übernehmen"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, CUE_TITLE)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=4)
    for verb, level, color in (("Pull", 7, "#8ab243"), ("Open", 41, "#be843b")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:ProbeInput", level)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle=color)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
    for result, text, y in ((7, "CAPTURED SEVEN", 28), (41, "CAPTURED FORTY ONE", 54)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raummeldung anzeigen",
                                   None, None, None, None, 120, y, subtitle=text)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", "var:ProbeResult", result)
    return story, raw, cue


def run(output, parallel=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = fixture()
    captured = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=CAPTURE_CUE_VALUE_KIND,
                                    source="var:ProbeInput", target_id="var:ProbeResult")
    if parallel:
        raw = append_sequence_step(captured, ROOM, PANEL, "LookAt", ROOM_CUE_STOP,
                                   None, None, cue, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raumfarbe setzen",
                                   None, None, None, 9, subtitle="#f0d23d")
        expected, _ = save_room_cue(raw, ROOM, cue, CUE_TITLE, allow_parallel_starts=True)
    else:
        expected = captured
    original = output / "station-existing.studio.json"
    original.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    saved, archive = output / "station-cue-capture.studio.json", output / "adventure.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} :is(input,textarea)").first

        def choose(id, label):
            print(f"{id}: {label}", flush=True)
            scope = page.locator("#" + id)
            box = scope.get_by_role("combobox")
            expect(box).to_be_visible(timeout=60000)
            if box.input_value() != label:
                box.click()
                scope.get_by_role("option", name=label, exact=True).click()
            expect(box).to_have_value(label, timeout=60000)

        def load(path, width):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 840}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            title = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=title, exact=True)
            menu = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(menu).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click()
            else:
                menu.click()
                page.get_by_role("button", name=title, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")
            choose("native-room", ROOM)
            choose("room-cue-select", CUE_TITLE)

        def download(button, holder, path):
            page.locator("#" + button).click()
            link = page.locator(f"#{holder} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(original, 1440)
            flag = "#room-cue-parallel-starts input[type=checkbox]"
            if parallel:
                expect(page.locator(flag)).not_to_be_checked()
                page.locator(flag).check()
                page.locator("#room-cue-save").click()
                expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
            else:
                choose("room-cue-action", CAPTURE_CUE_VALUE_KIND)
                choose("room-cue-source", "ProbeInput")
                choose("room-cue-target", "ProbeResult")
                page.locator("#room-cue-add").click()
                expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 2 Schritte.")
            download("studio-project-save", "studio-project-download", saved)
            actual_story, actual = parse_studio_project(saved.read_text(encoding="utf-8"))
            assert actual_story == story and parse_document(actual) == parse_document(expected)
            load(saved, 430)
            if parallel:
                expect(page.locator(flag)).to_be_checked()
            choose("room-cue-step", CAPTURE_STEP)
            expect(field("room-cue-action")).to_have_value(CAPTURE_CUE_VALUE_KIND)
            expect(field("room-cue-source")).to_have_value("ProbeInput")
            expect(field("room-cue-target")).to_have_value("ProbeResult")
            download("native-game-export-button", "native-game-export-file", archive)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(archive) as linked:
        from adventure_studio.studio_sequences import compose_story_project
        assert parse_document(linked.read("project.json").decode()) == parse_document(
            compose_story_project(story, expected))
        blobs = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-cue-capture.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": blobs,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--parallel" in sys.argv[2:])
