"""Prepared ordinary authoring witness for choosing raster text lifetime."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_raster_text_lifetime_scenario import LABELS, PANEL, ROOM, input_project, observe

CONTROL = "native-raster-imprint"
LINKED = "project.json", "tentacle.000", "tentacle.001"


def check_steps(raw):
    [seq] = [item for item in parse_document(raw).interaction_sequences
             if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "Open")]
    assert [(step.text, step.imprint) for step in seq.steps] == [(LABELS[0][2], True), (LABELS[1][2], False)]


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = input_project()
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "raster.studio.json", "desktop.zip", "adventure.zip")
    )
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                checkbox = page.locator("#" + CONTROL).get_by_role("checkbox")
                field = page.locator("#native-action-step-pick [role=combobox]")
                for i, (_, _, text) in enumerate(LABELS, 1):
                    field.click()
                    page.locator("#native-action-step-pick").get_by_role("option").filter(
                        has_text=re.compile(rf"^{i}\. .*{re.escape(text)}")).click()
                    expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                           ).to_have_value(re.compile(rf"/ Schritt {i}$"))
                    if i == 1 or width == 1440:
                        expect(checkbox).to_be_checked()
                    if i == 2:
                        if width == 1440:
                            checkbox.uncheck()
                            page.locator("#native-action-replace").click()
                        expect(checkbox).not_to_be_checked()
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_native = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_native).rooms == parse_document(raw).rooms
                    check_steps(saved_native)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        check_steps(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-raster-lifetime.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-raster-lifetime.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "raster.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    watch = play_station(game, output / "raster-lifetime", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert watch["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-raster-lifetime.json").write_text(json.dumps({
        **meta, **watch["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
