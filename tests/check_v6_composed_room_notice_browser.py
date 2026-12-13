"""Author the native composed notice through visible desktop and mobile controls."""
from hashlib import sha256
import os
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, RoomNoticeStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from check_v6_composed_room_notice import CASES, PANEL, PARTS, POSITION, ROOM, seed
from adventure_studio.studio_notice_composer import part_label

DISPLAY = "".join(map(part_label, PARTS))


def verify(raw):
    doc = parse_document(raw)
    item, = (value for value in doc.interaction_sequences if
             (value.room, value.hotspot_id, value.verb) == (ROOM, PANEL, "Pull"))
    assert item.steps == (RoomNoticeStep("", *POSITION, parts=PARTS),)


def browser(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed(composed=False)
    initial, saved, desktop, mobile = (output / name for name in (
        "seed.studio.json", "saved.studio.json", "desktop-reopened.studio.json", "mobile.studio.json"))
    initial.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, initial, saved), (1440, saved, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                picker = page.locator("#native-action-step-pick")
                pick = lambda pattern: picker.get_by_role("option", name=pattern)
                picker.get_by_role("combobox").click()
                if entry == initial:
                    pick(re.compile(r"Warten: 1 s")).click()
                    select(page, "native-action-kind", ROOM_NOTICE_KIND)
                    for axis, value in zip(("x", "y"), POSITION, strict=True):
                        page.locator(f"#native-notice-{axis} input").fill(str(value))
                    text = page.locator("#room-notice-part-text textarea")
                    preview = page.locator("#room-notice-part-preview textarea")
                    current = ""
                    for part in PARTS:
                        if part.kind == "text":
                            text.fill(part.value)
                            page.locator("#room-notice-part-add-text").click()
                        else:
                            select(page, "room-notice-part-value",
                                   part.value if part.kind == "number" else "Textwert: " + part.value)
                            page.locator("#room-notice-part-add-value").click()
                        current += part_label(part)
                        expect(preview).to_have_value(current)
                    page.locator("#native-action-replace").click()
                else:
                    # Playwright role-regex treats the "/" between variables as a delimiter.
                    picker.get_by_role("option", name=f"1. Raummeldung ({POSITION[0]}, {POSITION[1]}): {DISPLAY}",
                                       exact=True).click()
                expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(DISPLAY)))
                expect(page.locator("#room-notice-part-preview textarea")).to_have_value(DISPLAY)
                if width == 430:
                    bounds = page.locator("#room-notice-part-add-value").bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
                download(page, "studio-project-save", "studio-project-download", result)
                _, raw = parse_studio_project(result.read_text())
                verify(raw)
                if export and entry != initial:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == desktop.read_bytes() == mobile.read_bytes()
    if export:
        a, b = output / "1440.zip", output / "430.zip"
        assert a.read_bytes() == b.read_bytes()
        print("Desktop/430 export matches:", sha256(a.read_bytes()).hexdigest())


def native(output):
    from functools import partial
    import json
    from adventure_studio.scumm_station_probe import run as play_station
    from check_v6_named_native_inspection import extract
    from replay_station_v6_live_state_notice import observe_live_state_notice

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    project = game / "project.json"
    verify(project.read_text())
    observed = play_station(game, output / "observed", project, service_check_only=True,
                            service_observer=partial(observe_live_state_notice,
                                                     cases=tuple((verb, name) for verb, name, *_ in CASES)))
    ref = play_station(game, output / "reference", project)
    assert observed["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "composed-notice.json").write_text(json.dumps({**observed["service_observation"],
                                                          "both_endings_passed": True,
                                                          "checkpoint_unchanged": True}, indent=2) + "\n")


if __name__ == "__main__":
    mode, folder, *options = sys.argv[1:]
    if mode == "native":
        native(Path(folder))
    else:
        browser(Path(folder), export="--no-export" not in options)
