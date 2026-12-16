"""Verify editor round-trip, unsigned frame operands and native scheduler timing."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_frame_wait import FRAME_WAIT_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, replace_sequence_step, sequence_choices
from queued_game_actions_scenario import LINKED
from station_frame_wait_scenario import PANEL, ROOM, SKIP_KEY, SKIP_PANEL, VALUES, fixture

WAITS = tuple((PANEL, verb, 3, frames) for verb, frames in VALUES) + ((SKIP_PANEL, "Push", 0, 180),)


def project():
    story, raw = fixture()
    expected = raw
    for hotspot, verb, index, frames in WAITS:
        key = SKIP_KEY if verb == "Push" else f"{ROOM}|{hotspot}|{verb}"
        expected = replace_sequence_step(expected, key, index,
                                         FRAME_WAIT_KIND, None, None, None, frames)
    return story, raw, expected


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = project()
    seed_path, saved = (output / name for name in ("seed.studio.json", "frame-waits.studio.json"))
    seed_path.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"),
                                 args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, name in ((1440, seed_path, "desktop.zip"), (430, saved, "adventure.zip")):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                for hotspot, verb, index, frames in WAITS:
                    select(page, "native-hotspot", hotspot)
                    action = f"{ROOM} / {hotspot} / {verb}"
                    caption = next(label for label, key in sequence_choices(raw) if key == SKIP_KEY) if verb == "Push" else action + " [sonst/immer]"
                    select(page, "native-condition-sequence", caption)
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(action)
                    wait = page.locator("#native-action-step-pick")
                    wait.get_by_role("combobox").click()
                    label = f"{index+1}. Warten: 1 s" if width == 1440 else f"{index+1}. Spielbilder warten: {frames}"
                    wait.get_by_role("option", name=label, exact=True).click()
                    amount = page.locator("#native-action-amount input")
                    if width == 1440:
                        select(page, "native-action-kind", FRAME_WAIT_KIND)
                        amount.fill(str(frames))
                        amount.press("Tab")
                        page.locator("#native-action-replace").click()
                    else:
                        expect(amount).to_have_value(str(frames))
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(rf"Spielbilder warten: {frames}"))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", output / name)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    archive = output / "adventure.zip"
    assert sha(archive) == sha(output / "desktop.zip")
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: hashlib.sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-frame-waits.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": files, "archive_sha256": sha(archive), "saved_sha256": sha(saved),
    }, indent=2) + "\n")


def verify_linked_operands(data):
    decoded = bytes(byte ^ 0x69 for byte in data)
    signatures = {"32768_updates": "01 00 80 ca", "65535_updates": "01 ff ff ca"}
    for chunk in _descendants(parse_chunks(decoded)):
        if chunk.tag == "VERB":
            code = decoded[chunk.offset + 8:chunk.end]
            if all(bytes.fromhex(value) in code for value in signatures.values()):
                return signatures
    raise AssertionError("The linked wait lacks its two full unsigned frame counts")


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station
    from replay_station_v6_frame_waits import observe_frame_waits

    meta = json.loads((output / "browser-frame-waits.json").read_text())
    archive, saved, desktop = (output / name for name in ("adventure.zip", "frame-waits.studio.json", "desktop.zip"))
    assert sha(archive) == sha(desktop) == meta["archive_sha256"] and sha(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha(game / name) for name in LINKED} == meta["linked_sha256"]
    operands = verify_linked_operands((game / "tentacle.001").read_bytes())
    proof = play_station(game, output / "frame-waits", game / "project.json",
                         service_check_only=True, service_observer=observe_frame_waits)
    assert proof["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-frame-waits.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "linked_operands": operands,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
