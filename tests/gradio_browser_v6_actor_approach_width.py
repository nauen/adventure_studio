"""Prepared ordinary authoring witness for an actor's automatic approach width."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_actor_approach_width_scenario import AUTHORED_WIDTH, PANEL, QUERY, ROBOT, ROOM, input_project, observe

SET = "Annäherungsbreite einer Figur setzen"
READ = "Annäherungsbreite einer Figur als Spielwert speichern"
LINKED = "project.json", "tentacle.000", "tentacle.001"


def check_steps(raw):
    doc = parse_document(raw)
    seq = {item.verb: item.steps for item in doc.interaction_sequences
           if (item.room, item.hotspot_id) == (ROOM, PANEL)}
    assert type(seq["Close"][0]).__name__ == "SetActorApproachWidthStep"
    assert type(seq["Pull"][0]).__name__ == "SampleActorApproachWidthStep"


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = input_project()
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "approach-width.studio.json", "desktop.zip", "adventure.zip")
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
                report = page.locator("#native-action-steps textarea")
                for verb, kind in (("Close", SET), ("Pull", READ)):
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    if width == 1440:
                        action = page.locator("#native-action-kind")
                        field = action.get_by_role("combobox")
                        field.click()
                        field.press("Control+a")
                        field.press_sequentially(kind, delay=12)
                        action.get_by_role("option", name=kind, exact=True).click()
                        select(page, "native-action-actor", ROBOT)
                        if verb == "Close":
                            amount = page.locator("#native-action-amount input")
                            amount.fill(str(AUTHORED_WIDTH))
                            amount.press("Tab")
                            page.locator("#native-action-add-selected").click()
                            for current in (4, 3, 2):
                                text = f"{current}. {ROBOT} · Annäherungsbreite = {AUTHORED_WIDTH}"
                                expect(report).to_have_value(re.compile(r"^" + re.escape(text), re.M))
                                # A reorder resets the visible selection to step one.
                                # Select the moved card again before moving it further.
                                select(page, "native-action-step-pick", text)
                                expect(page.locator("#native-action-step-selection textarea")).to_have_value(
                                    re.compile(rf"/ Schritt {current}$"))
                                page.locator("#native-action-step-up").click()
                        else:
                            select(page, "native-action-target", f"Variable: {QUERY}")
                            page.locator("#native-action-replace").click()
                    result = str(AUTHORED_WIDTH) if verb == "Close" else QUERY
                    expect(report).to_have_value(re.compile(r"^1\. .*" + re.escape(result), re.M))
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
    (output / "browser-approach-width.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-approach-width.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "approach-width.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    watch = play_station(game, output / "approach-width", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert watch["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-approach-width.json").write_text(json.dumps({
        **meta, **watch["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
