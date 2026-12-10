"""Normal Studio authoring and native proof of reevaluation inside a running cue."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND, ContinueCueIf
from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, parse_document
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_live_cue_condition_fixture import CUE, CURRENT, NEEDED, REACHED, ROOM, observe, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def verify(raw):
    [cue] = [row for row in parse_document(raw).room_cues if (row.room, row.label) == (ROOM, CUE)]
    assert cue.steps == (DelayStep(3), ContinueCueIf(CURRENT, "==", NEEDED), SetGameVariableStep(REACHED, 1))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    baseline, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "live-cue-condition.studio.json", "desktop.zip", "adventure.zip")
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
                select(page, "room-cue-select", CUE)
                step = page.locator("#room-cue-step [role=combobox]")
                step.click()
                page.locator("#room-cue-step").get_by_role("option", name=re.compile(r"^2\. ")).click()
                if width == 1440:
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value("Spielvariable setzen")
                    select(page, "room-cue-action", CONTINUE_CUE_KIND)
                    select(page, "room-cue-target", CURRENT)
                    select(page, "room-cue-comparison", "gleich")
                    select(page, "room-cue-source", NEEDED)
                    page.locator("#room-cue-replace").click()
                    expect(page.locator("#room-cue-status textarea")).to_have_value("Aktionen gespeichert: 3 Schritte.")
                expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(CONTINUE_CUE_KIND)
                expect(page.locator("#room-cue-target [role=combobox]")).to_have_value(CURRENT)
                expect(page.locator("#room-cue-comparison [role=combobox]")).to_have_value("gleich")
                expect(page.locator("#room-cue-source [role=combobox]")).to_have_value(NEEDED)
                expect(page.locator("#room-cue-value input")).to_be_hidden()
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(saved_raw)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-live-cue-condition.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    meta = json.loads((output / "browser-live-cue-condition.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "live-cue-condition.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "live-cue-condition", game / "project.json",
                         service_check_only=True, service_observer=observe, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-live-cue-condition.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
