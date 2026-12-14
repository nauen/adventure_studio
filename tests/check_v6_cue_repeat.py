"""Normal Studio named-cue repetition: save, reopen, export and run it."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_cue_repeat_fixture import LABEL, ROOM, observe, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"
CONTROL = "#room-cue-repetitions input"
CONTINUOUS = "#room-cue-repeat-until-stopped input"


def verify_authored(raw, continuous=False):
    [cue] = [row for row in parse_document(raw).room_cues if (row.room, row.label) == (ROOM, LABEL)]
    if continuous:
        assert cue.repeat_until_stopped and cue.repetitions == 1 and len(cue.steps) == 3 and len(cue.on_cancel) == 1
    else:
        assert not cue.repeat_until_stopped and cue.repetitions == 3 and len(cue.steps) == 4 and len(cue.on_cancel) == 2


def browser(output, continuous=False):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    if continuous:
        from station_continuous_cue_fixture import seed as selected_seed
    else:
        selected_seed = seed
    story, raw = selected_seed()
    baseline, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "cue-repeat.studio.json", "desktop.zip", "adventure.zip")
    )
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, baseline, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "room-cue-select", LABEL)
                repetitions = page.locator(CONTROL)
                forever = page.locator(CONTINUOUS)
                if width == 1440:
                    if continuous:
                        expect(forever).not_to_be_checked()
                        forever.check()
                    else:
                        repetitions.fill("3")
                        repetitions.press("Tab")
                    page.locator("#room-cue-save").click()
                    expect(page.locator("#room-cue-status textarea")).to_have_value("Hintergrundablauf gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify_authored(saved_raw, continuous)
                if continuous:
                    expect(forever).to_be_checked()
                    expect(repetitions).to_be_disabled()
                else:
                    expect(repetitions).to_have_value("3")
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify_authored(bundle.read("project.json").decode(), continuous)
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-cue-repeat.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output, continuous=False):
    if continuous:
        from station_continuous_cue_fixture import observe as observer
    else:
        observer = observe
    meta = json.loads((output / "browser-cue-repeat.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "cue-repeat.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "cue-repeat", game / "project.json",
                         service_check_only=True, service_observer=observer, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-cue-repeat.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]), "--continuous" in sys.argv[3:])
