"""Author and reopen object direction and its readback through the normal editor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import OBJECT_DIRECTION_VALUE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_object_approach_direction, compose_story_project, replace_sequence_step
from gradio_browser_v6_costume_preload import download, open_project, select
from queued_game_actions_scenario import LINKED
from station_object_direction_scenario import OBJECTS, PANEL, READ_ACTIONS, ROOM, VARIABLE, seed


def run(output, author_only=False):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "object-direction.studio.json", "desktop.zip", "adventure.zip")
    )
    source.write_text(canonical_studio_project(story, raw))
    expected = raw
    for subject, _, cardinal in OBJECTS:
        expected = author_object_approach_direction(expected, ROOM, subject, cardinal)
    for verb, subject in READ_ACTIONS:
        identity = f"{ROOM}|{PANEL}|{verb}"
        expected = replace_sequence_step(expected, identity, 0, OBJECT_DIRECTION_VALUE_KIND,
                                         subject, None, "var:" + VARIABLE, None)
    labels = {h.id: h.label or h.id for r in parse_document(raw).rooms if r.name == ROOM for h in r.hotspots}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                    executable_path=os.environ.get("TEST_CHROME_PATH"),
                                    args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path, archive in ((1440, source, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                direction = page.locator("#object-approach-direction [role=combobox]")
                if not direction.is_visible():
                    page.locator("#native-room-workspace button.label-wrap").first.click()
                for subject, caption, _ in OBJECTS:
                    select(page, "native-hotspot", subject)
                    if width == 1440:
                        expect(direction).to_have_value("Spielstandard")
                        select(page, "object-approach-direction", caption)
                        page.locator("#object-approach-direction-save").click()
                        expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                            "Objektausrichtung gespeichert.")
                    expect(direction).to_have_value(caption)
                    bounds = direction.bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
                select(page, "native-hotspot", PANEL)
                for verb, subject in READ_ACTIONS:
                    action = f"{ROOM} / {PANEL} / {verb}"
                    select(page, "native-condition-sequence", action + " [sonst/immer]")
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(action)
                    text = re.compile(re.escape(f"Objektausrichtung von {subject} in {VARIABLE} speichern"))
                    steps = page.locator("#native-action-steps textarea")
                    picker = page.locator("#native-action-step-pick")
                    if width == 1440:
                        picker.get_by_role("combobox").click()
                        picker.get_by_role("option", name=re.compile(r"Warten: 1 s")).click()
                        select(page, "native-action-kind", OBJECT_DIRECTION_VALUE_KIND)
                        select(page, "native-action-actor", labels[subject])
                        select(page, "native-action-target", f"Variable: {VARIABLE}")
                        page.locator("#native-action-replace").click()
                    expect(steps).to_have_value(text)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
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
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-object-direction.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
