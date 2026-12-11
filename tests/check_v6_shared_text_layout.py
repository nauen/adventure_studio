"""Author the shared text placement in Chrome and replay the exact export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND, SHARED_TEXT_LAYOUT_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields
from examples.build_station import EXAMPLE, author_project
from probe_v6_shared_native_text_default import witness

POSITION = (168, 22)
DEFAULT = (168, 50)
OVERRIDE = (168, 78)
PLAN = (
    (SHARED_TEXT_LAYOUT_KIND, None, POSITION),
    (ROOM_NOTICE_KIND, "SCOPE", None),
    (SHARED_TEXT_LAYOUT_KIND, None, DEFAULT),
    (ROOM_NOTICE_KIND, "SCOPE", None),
    ("Gesprochene Zeile", "YOU CAN HEAR ME", None),
    (ROOM_NOTICE_KIND, "SCOPE", OVERRIDE),
    (ROOM_NOTICE_KIND, "SCOPE", None),
    (SHARED_TEXT_LAYOUT_KIND, None, POSITION),
    (ROOM_NOTICE_KIND, "SCOPE", None),
)
SAVE_LOAD_PLAN = (
    ("Open", SHARED_TEXT_LAYOUT_KIND, None, DEFAULT),
    ("Pull", SHARED_TEXT_LAYOUT_KIND, None, OVERRIDE),
    ("LookAt", ROOM_NOTICE_KIND, "SCOPE", None),
)
KEY = "Service|StatusPanel|Close"


def validate(raw):
    for i, (kind, message, point) in enumerate(PLAN):
        fields = sequence_step_fields(raw, KEY, i)
        assert fields[0] == kind and fields[8] == (message or ""), fields
        if kind != "Gesprochene Zeile":
            assert fields[5:7] == (point or (None, None)), fields
        if kind == SHARED_TEXT_LAYOUT_KIND:
            assert fields[3] == "color:3" and fields[7] == "left", fields
        if kind == "Gesprochene Zeile":
            assert fields[1] is None and (len(fields) == 9 or fields[9] is None), fields


def browser(output, *, save_load=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    source, authored = (output / name for name in ("source.studio.json", "authored.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=65000)
        for width, entry in ((1440, source), (430, authored)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(65000)
            try:
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, entry, width == 430)
                select(page, "native-room", "Service")
                select(page, "native-hotspot", "StatusPanel")
                def add_step(verb, i, kind, message, point):
                    select(page, "native-action-verb", verb)
                    choose_action(page, kind)
                    if kind == SHARED_TEXT_LAYOUT_KIND:
                        expect(page.locator("#native-shared-text-layout-help")).to_be_visible()
                        expect(page.locator("#native-notice-text")).not_to_be_visible()
                        select(page, "native-action-target", "Palettenplatz 3")
                        page.get_by_role("radio", name="Linksbündig", exact=True).check()
                    elif kind == ROOM_NOTICE_KIND:
                        page.locator("#native-notice-text textarea").fill(message)
                    else:
                        select(page, "native-action-actor", "Spielfigur")
                        page.locator("#native-action-subtitle textarea").fill(message)
                    if kind != "Gesprochene Zeile":
                        for key, n in zip(("x", "y"), point or (None, None)):
                            page.locator(f"#native-notice-{key} input").fill("" if n is None else str(n))
                    page.locator("#native-action-add").click()
                    result = "Gemeinsame Textvorgabe" if kind == SHARED_TEXT_LAYOUT_KIND else message
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(rf"^{i+1}\. .*{re.escape(result)}", re.M))
                if width == 1440:
                    for i, (kind, message, point) in enumerate(PLAN):
                        add_step("Close", i, kind, message, point)
                    if save_load:
                        for verb, kind, message, point in SAVE_LOAD_PLAN:
                            add_step(verb, 0, kind, message, point)
                    download(page, "studio-project-save", "studio-project-download", authored)
                    _, raw = parse_studio_project(authored.read_text())
                    validate(raw)
                    if save_load:
                        for verb, kind, message, point in SAVE_LOAD_PLAN:
                            fields = sequence_step_fields(raw, f"Service|StatusPanel|{verb}", 0)
                            assert fields[0] == kind and fields[5:7] == (point or (None, None)), fields
                            assert fields[8] == (message or ""), fields
                select(page, "native-condition-sequence", "Service / StatusPanel / Close [sonst/immer]")
                expect(page.locator("#native-action-steps textarea")).to_have_value(
                    re.compile(r"Gemeinsame Textvorgabe \(168, 50\).*YOU CAN HEAR ME", re.S))
                if width == 430:
                    select(page, "native-action-step-pick", "3. Gemeinsame Textvorgabe (168, 50): linksbündig")
                    expect(page.locator("#native-notice-x input")).to_have_value("168")
                    expect(page.locator("#native-notice-y input")).to_have_value("50")
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failed.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    from adventure_studio.scumm_station_probe import run as station

    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    validate(parse_studio_project((output / "authored.studio.json").read_text())[1])
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = station(game, output / "render", game / "project.json",
                       service_check_only=True, service_observer=witness)
    assert observed["service_check_passed"]
    ends = station(game, output / "ends", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "author-layout-evidence.json").write_text(json.dumps({
        "passed": True, **observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "native_hashes": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    if "--native" in sys.argv:
        native(output)
    else:
        browser(output, save_load="--save-load-fixture" in sys.argv)
