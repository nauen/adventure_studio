"""Normal Studio authoring acceptance for a native aggregate music level."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_music_master_level import (
    MASTER_MUSIC_LEVEL_READ, MASTER_MUSIC_LEVEL_SET, ReadMasterMusicLevelStep, SetMasterMusicLevelStep,
)
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_steps
from station_imuse_master_mix_author_fixture import PANEL, ROOM, observe, source

LINKED = "project.json", "tentacle.000", "tentacle.001"
ACTIONS = (
    ("Open", 3, MASTER_MUSIC_LEVEL_READ, "MasterBefore"),
    ("Close", 0, MASTER_MUSIC_LEVEL_SET, 0),
    ("LookAt", 0, MASTER_MUSIC_LEVEL_SET, "MasterBefore"),
)


def verify(raw):
    doc = parse_document(raw)
    for verb, index, kind, value in ACTIONS:
        [seq] = [item for item in doc.interaction_sequences
                 if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        expected = ReadMasterMusicLevelStep(value) if kind == MASTER_MUSIC_LEVEL_READ else SetMasterMusicLevelStep(value)
        assert seq.steps[index] == expected


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "master-mix.studio.json", "desktop.zip", "adventure.zip")
    )
    input_file.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, input_file, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                for verb, index, kind, value in ACTIONS:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    if width == 1440:
                        prior = sequence_steps(raw, f"{ROOM}|{PANEL}|{verb}")
                        select(page, "native-action-step-pick", f"{index+1}. {prior[index]}")
                        expect(page.locator("#native-action-step-selection textarea")).to_have_value(
                            re.compile(rf"/ Schritt {index+1}$"))
                        action = page.locator("#native-action-kind")
                        field = action.get_by_role("combobox")
                        field.click()
                        field.press("Control+a")
                        field.press_sequentially(kind, delay=10)
                        action.get_by_role("option", name=kind, exact=True).click()
                        if isinstance(value, str):
                            select(page, "native-action-target", f"Variable: {value}")
                        else:
                            select(page, "native-action-target", "Fester Pegel")
                            amount = page.locator("#native-action-amount input")
                            amount.fill(str(value))
                            amount.press("Tab")
                        page.locator("#native-action-replace").click()
                    expect(report).to_have_value(re.compile(rf"^{index+1}\. .*{re.escape(kind)}", re.M))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    restored_story, restored = parse_studio_project(saved.read_text())
                    assert restored_story == story and parse_document(restored).rooms == parse_document(raw).rooms
                    verify(restored)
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
    (output / "browser-master-mix.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    meta = json.loads((output / "browser-master-mix.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "master-mix.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "master-mix", game / "project.json",
                         service_check_only=True, service_observer=observe, raw_pcm=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-master-mix.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
