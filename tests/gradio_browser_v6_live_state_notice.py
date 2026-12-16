"""Author a room notice with changing game state in the regular Studio."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, replace_sequence_step
from gradio_browser_v6_costume_preload import download, open_project, select
from queued_game_actions_scenario import LINKED
from station_live_state_notice_scenario import PANEL, POSITION, PREFIX, ROOM, SUFFIX, VARIABLE, seed


def run(output, author_only=False, *, make_seed=seed, ref=None, option=None, before=PREFIX, after=SUFFIX):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = make_seed()
    ref = ref or "var:" + VARIABLE
    option = option or VARIABLE
    key = f"{ROOM}|{PANEL}|Pull"
    action = f"{ROOM} / {PANEL} / Pull"
    expected = replace_sequence_step(raw, key, 0, ROOM_NOTICE_KIND, ref, after,
                                     None, None, *POSITION, subtitle=before)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "live-notice.studio.json", "desktop.zip", "adventure.zip")
    )
    source.write_text(canonical_studio_project(story, raw))
    name = ref.split(":", 1)[1]
    description = re.escape(f"{before}[{name}]{after}")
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
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", action + " [sonst/immer]")
                expect(page.locator("#native-condition-selection textarea")).to_have_value(action)
                steps = page.locator("#native-action-steps textarea")
                target = page.locator("#native-notice-value").get_by_role("combobox")
                prefix = page.locator("#native-notice-text textarea")
                suffix = page.locator("#native-notice-suffix textarea")
                picker = page.locator("#native-action-step-pick")
                if width == 1440:
                    picker.get_by_role("combobox").click()
                    picker.get_by_role("option", name=re.compile(r"Warten: 1 s")).click()
                    select(page, "native-action-kind", ROOM_NOTICE_KIND)
                    select(page, "native-notice-value", option)
                    prefix.fill(before)
                    suffix.fill(after)
                    for axis, value in zip(("x", "y"), POSITION, strict=True):
                        page.locator(f"#native-notice-{axis} input").fill(str(value))
                    page.locator("#native-action-replace").click()
                    expect(steps).to_have_value(re.compile(description))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    expect(steps).to_have_value(re.compile(description))
                    picker.get_by_role("combobox").click()
                    picker.get_by_role("option", name=re.compile(description)).click()
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(ROOM_NOTICE_KIND)
                    expect(target).to_have_value(option)
                    expect(prefix).to_have_value(before)
                    expect(suffix).to_have_value(after)
                    bounds = target.bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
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
    (output / "browser-live-notice.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), author_only="--author-only" in sys.argv[2:])
