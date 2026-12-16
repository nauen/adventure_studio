"""Author a scene exit, observe the absent figure, and bring it back."""
import argparse
from pathlib import Path
import re

from adventure_studio.scumm_actor_leave import ACTOR_LEAVE_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_walk_target import PLACE_OBJECT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, sequence_steps
from check_v6_named_native_inspection import native
from test_actor_leave_stage import ACTOR, ID, PANEL, ROOM, seed


def projects():
    story, raw = seed()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Warten", None, None, None, 1)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", PLACE_OBJECT_KIND, ACTOR, None, PANEL, None)
    target = replace_sequence_step(raw, ID, 0, ACTOR_LEAVE_KIND, ACTOR, None, None, None)
    rooms = [room.name for room in parse_document(raw).rooms]
    return story, raw, target, rooms.index(ROOM) + 1


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    story, raw, expected, local = projects()
    value = f"inspection-actor-room:{ACTOR}"
    source.write_text(canonical_studio_project(story, raw))
    saved = output / "station-scene-exit.studio.json"
    normal = output / "normal.zip"
    mobile = output / "normal-mobile.zip"
    viewports = ((1440, normal), (430, mobile))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, archive in viewports:
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source if width == 1440 else saved, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                if width == 1440:
                    select(page, "native-action-step-pick", f"1. {sequence_steps(raw, ID)[0]}")
                    widget = page.locator("#native-action-kind")
                    combo = widget.get_by_role("combobox")
                    combo.click()
                    combo.fill(ACTOR_LEAVE_KIND)
                    widget.get_by_role("option", name=ACTOR_LEAVE_KIND, exact=True).click()
                    select(page, "native-action-actor", ACTOR)
                    page.locator("#native-action-replace").click()
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    re.compile(re.escape(sequence_steps(expected, ID)[0])))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    reopened, document = parse_studio_project(saved.read_text())
                    assert reopened == story and parse_document(document) == parse_document(expected)

                download(page, "native-game-export-button", "native-game-export-file", archive)
                if width == 1440:
                    continue
                assert normal.read_bytes() == mobile.read_bytes()
                label = "Figur: aktueller Raum: Wartungsroboter"
                for verb, readings, before, after in (
                        ("Open", (local, 0), ROOM, "in keinem Raum"),
                        ("Close", (0, local), "in keinem Raum", ROOM)):
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    select(page, "native-inspection-value", label)
                    diagnostic = output / f"{verb}-diagnostic.zip"
                    download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                    folder = output / verb
                    folder.mkdir()
                    log = native(normal, diagnostic, folder, value=value, readings=readings,
                                 frame_area=(310, 347, 712, 370), run_control=(verb == "Open"),
                                 target_verb=verb, warmup_verb=None if verb == "Open" else "Open",
                                 target_point=(329, 270), warmup_point=(329, 270),
                                 pause_color=(255, 222, 74))
                    upload = page.locator("#native-inspection-log")
                    if verb == "Close":
                        upload.get_by_role("button", name="Clear", exact=True).click()
                    upload.locator("input[type=file]").set_input_files(str(log))
                    expect(page.locator("#native-inspection-result textarea")).to_have_value(
                        f"{label}: vorher {before}, nachher {after}")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.output)
