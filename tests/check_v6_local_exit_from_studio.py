"""Normal Studio authoring of an immediate departure action, followed by stock playback."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import ObjectStateStep, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_sequences import _describe, edit_room_cue_action, save_room_cue
from check_v6_named_native_inspection import extract
from gradio_browser_v6_costume_preload import download, open_project, select
from probe_v6_local_exit_control import MARKER, ROOM, X, Y, test_native, with_marker

TITLE = "Pruefanzeige beim Gehen"
TRIGGER = "Beim Verlassen (sofort im Raum)"
TARGET = "Pruefanzeige (ExitProbeMarker)"


def run(evidence, out):
    out.mkdir(parents=True, exist_ok=True)
    source, saved = (out / n for n in ("before.studio.json", "departure.studio.json"))
    with ZipFile(evidence) as archive:
        story, raw = parse_studio_project(archive.read("layout.studio.json").decode())
    fixture = json.loads(story)
    fixture["story"]["items"].append({"description": "Departing room test", "id": MARKER,
                                      "name": "Pruefanzeige", "role": "decoration", "scene_id": ROOM})
    fixture["story"]["placements"].append({"item_id": MARKER, "x": X, "y": Y})
    story = canonical_story_json(parse_story_document(json.dumps(fixture)))
    source.write_text(canonical_studio_project(story, canonical_json(with_marker(raw))))
    story, initial = parse_studio_project(source.read_text())
    expected, cue_id = save_room_cue(initial, ROOM, None, TITLE, scope="room", start_on_exit=True)
    expected = edit_room_cue_action(expected, ROOM, cue_id, "steps", "append",
                                    kind="Objektzustand setzen", target_id=MARKER, amount=2)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                editor = page.locator("#room-cue-editor")
                status = editor.locator("#room-cue-status :is(input,textarea)").first
                trigger = editor.get_by_role("radio", name=TRIGGER, exact=True)
                if width == 1440:
                    editor.get_by_role("button", name="Neuer Ablauf", exact=True).click()
                    editor.locator("#room-cue-name :is(input,textarea)").first.fill(TITLE)
                    trigger.check()
                    editor.locator("#room-cue-save").click()
                    expect(status).to_have_value("Hintergrundablauf gespeichert.")
                    select(page, "room-cue-action", "Objektzustand setzen")
                    select(page, "room-cue-target", TARGET)
                    editor.locator("#room-cue-value input").fill("2")
                    editor.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_raw) == parse_document(expected)
                select(page, "room-cue-select", TITLE)
                expect(trigger).to_be_checked()
                expect(editor.get_by_role("radio", name="Nur in diesem Raum", exact=True)).to_be_checked()
                select(page, "room-cue-step", f"1. {_describe(ObjectStateStep(MARKER, 2))}")
                expect(editor.locator("#room-cue-value input")).to_have_value("2")
                download(page, "native-game-export-button", "native-game-export-file", out / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(out / f"chrome-{width}-failure.png"), timeout=10000)
                (out / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (out / "game-1440.zip").read_bytes() == (out / "game-430.zip").read_bytes()


def replay(out):
    desktop = (out / "game-1440.zip").read_bytes()
    native = out / "game-430.zip"
    assert native.read_bytes() == desktop
    game = extract(native, out / "linked")
    document = parse_document((game / "project.json").read_text())
    cue, = (c for c in document.room_cues if c.label == TITLE)
    assert cue.scope == "room" and cue.start_on_exit and cue.steps == (ObjectStateStep(MARKER, 2),)
    result = test_native(game, out / "native", document, full=True)
    (out / "local-exit-studio-proof.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "archive_sha256": sha256(desktop).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
        "initial_and_return": result, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--native":
        replay(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[1]), Path(sys.argv[2]))
