"""Calculate from two independently scoped values via the normal routine editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_value_calculation import CALCULATE_GAME_VALUE_KIND
from gradio_browser_station_cue_capture import CUE_TITLE, ROOM
from station_cue_temporary_values_acceptance import KIND, TEMP, native, seed

OFFSET = "Zuschlag"
SUMMARY = f"4. {CALCULATE_GAME_VALUE_KIND}: temporär: {TEMP} + temporär: {OFFSET} → temporär: {TEMP}"


def project():
    story, raw, cue = seed()
    for kind, target, amount, source in (
        (KIND["start-value"], TEMP, None, "var:ProbeInput"),
        (KIND["set"], OFFSET, 1, None),
        ("Warten", None, 4, None),
        (CALCULATE_GAME_VALUE_KIND, "var:ProbeResult", None, "var:ProbeInput"),
        (KIND["publish"], "var:ProbeResult", None, TEMP),
    ):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind,
                                   target_id=target, amount=amount, source=source,
                                   comparison="+", calculation_right=0)
    expected = edit_room_cue_action(raw, ROOM, cue, "steps", "replace", 3,
                                    kind=CALCULATE_GAME_VALUE_KIND, target_id="local:" + TEMP,
                                    source="local:" + TEMP, comparison="+", calculation_right="local:" + OFFSET)
    return story, raw, expected


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "initial.studio.json"
    desktop = output / "station-cue-capture.studio.json"
    story, raw, expected = project()
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, desktop)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "room-cue-select", CUE_TITLE)
                if width == 1440:
                    select(page, "room-cue-step", f"4. {CALCULATE_GAME_VALUE_KIND}: var:ProbeInput + 0 → ProbeResult")
                    select(page, "room-cue-target", "Temporär: " + TEMP)
                    select(page, "room-cue-source", "Temporär: " + TEMP)
                    select(page, "room-cue-calculation-right", "Temporär: " + OFFSET)
                    page.locator("#room-cue-replace").click()
                    expect(page.locator("#room-cue-status textarea, #room-cue-status input")).to_have_value(
                        re.compile("Aktionen gespeichert: 5 Schritt"))
                select(page, "room-cue-step", SUMMARY)
                for key, label in (("target", TEMP), ("source", TEMP), ("calculation-right", OFFSET)):
                    expect(page.locator("#room-cue-" + key).get_by_role("combobox")).to_have_value(
                        "Temporär: " + label)
                path = desktop if width == 1440 else output / "mobile.studio.json"
                download(page, "studio-project-save", "studio-project-download", path)
                saved_story, saved_native = parse_studio_project(path.read_text())
                assert saved_story == story and parse_document(saved_native) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file",
                         output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip"))
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == (output / "mobile.studio.json").read_bytes()
    archive = output / "adventure.zip"
    assert archive.read_bytes() == (output / "adventure-desktop.zip").read_bytes()
    with ZipFile(archive) as linked:
        hashes = {n: sha256(linked.read(n)).hexdigest() for n in ("tentacle.000", "tentacle.001")}
    (output / "browser-cue-capture.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "saved_sha256": sha256(desktop.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "mobile_export_identical": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[2])
    if sys.argv[1] == "browser":
        author(output)
    else:
        native(output, output / "stock")
