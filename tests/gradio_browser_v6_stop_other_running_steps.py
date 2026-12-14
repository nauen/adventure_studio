"""Ordinary Studio authoring for stopping other live scripts, not the current step."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_stop_other_running_steps_scenario import PANEL, ROOM, observe, seeded_project

KIND = "Andere laufende Abläufe sofort beenden"
IDENTITY = f"{ROOM} / {PANEL} / Pull [sonst/immer]"
LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_order(raw):
    [sequence] = [seq for seq in parse_document(raw).interaction_sequences
                  if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Pull")]
    assert [type(step).__name__ for step in sequence.steps] == ["RoomColor", "StopOtherScriptsStep", "RoomColor"]


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "stop-others.studio.json", "desktop.zip", "adventure.zip")
    )
    seeded_project(seed)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, output_zip in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", IDENTITY)
                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    picker = page.locator("#native-action-kind [role=combobox]")
                    # Let the selected variant finish loading before
                    # searching the virtualized action menu with real keys.
                    expect(steps).to_have_value(re.compile(r"^2\. .+", re.M))
                    picker.click()
                    picker.press("Control+a")
                    picker.press_sequentially(KIND, delay=18)
                    page.locator("#native-action-kind").get_by_role("option", name=KIND, exact=True).click()
                    expect(picker).to_have_value(KIND)
                    page.locator("#native-action-add-selected").click()
                    expect(steps).to_have_value(re.compile(r"^3\. " + re.escape(KIND), re.M))
                    page.locator("#native-action-step-up").click()
                expect(steps).to_have_value(re.compile(r"^2\. " + re.escape(KIND), re.M))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    story, raw = parse_studio_project(saved.read_text())
                    assert story == parse_studio_project(seed.read_text())[0]
                    prove_order(raw)
                download_game(page, output_zip)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        prove_order(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-stop-others.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def replay(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-stop-others.json").read_text())
    archive, saved, desktop = (output / name for name in
                              ("adventure.zip", "stop-others.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {path: sha256(linked.read(path)).hexdigest() for path in LINKED} == meta["linked_sha256"]
        for path in (*LINKED, "story.json", "game-goal.json"):
            (game / path).write_bytes(linked.read(path))
    witness = play_station(game, output / "stop-others", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert witness["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-stop-others.json").write_text(json.dumps({
        **meta, **witness["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": run, "native": replay}[sys.argv[1]](Path(sys.argv[2]))
