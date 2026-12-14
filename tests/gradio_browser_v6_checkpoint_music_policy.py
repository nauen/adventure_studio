"""Prepared UI contract: both ends of a slot share its music setting."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_checkpoint_music_policy_scenario import ACTIONS, PANEL, ROOM, SLOTS, input_project, observe

CONTROL = "native-checkpoint-sound-mode"
MODES = ("Gespeicherte Musik wiederherstellen", "Laufende Musik beibehalten")
LINKED = "project.json", "tentacle.000", "tentacle.001"


def run(output: Path):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, ids = input_project()
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "checkpoint.studio.json", "desktop.zip", "adventure.zip")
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
                amount = page.locator("#native-action-amount input")
                control = page.locator("#" + CONTROL)
                report = page.locator("#native-action-steps textarea")
                for i, (identifier, (label, _, _)) in enumerate(zip(ids, ACTIONS, strict=True)):
                    slot, mode = SLOTS[i // 2], MODES[i // 2]
                    operation = "Zwischenstand sichern" if i % 2 == 0 else "Zwischenstand laden"
                    if width == 1440:
                        select(page, "native-action-verb", label)
                        action = page.locator("#native-action-kind").get_by_role("combobox")
                        if action.input_value() != operation:
                            action.click()
                            action.press("Control+a")
                            action.press_sequentially(operation, delay=18)
                            page.locator("#native-action-kind").get_by_role(
                                "option", name=operation, exact=True).click()
                        expect(action).to_have_value(operation)
                        amount.fill(str(slot))
                        amount.press("Tab")
                        if i % 2 == 0:
                            control.get_by_role("radio", name=mode, exact=True).check()
                        # A restore does not select the mode again; it must
                        # inherit the policy of the selected slot.
                        expect(control.get_by_role("radio", name=mode, exact=True)).to_be_checked()
                        page.locator("#native-action-add").click()
                    else:
                        chooser = page.locator("#native-condition-sequence")
                        chooser.get_by_role("combobox").click()
                        pattern = re.compile(rf"{ROOM} / {PANEL} / (?:{re.escape(identifier)}|{re.escape(label)}) \[sonst/immer\]")
                        chooser.get_by_role("option").filter(has_text=pattern).click()
                        step = page.locator("#native-action-step-pick")
                        step.get_by_role("combobox").click()
                        step.get_by_role("option", name=re.compile(re.escape(operation))).click()
                        expect(amount).to_have_value(str(slot))
                        expect(control.get_by_role("radio", name=mode, exact=True)).to_be_checked()
                    expect(report).to_have_value(re.compile(re.escape(operation)))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_native = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_native).rooms == parse_document(raw).rooms
                    assert parse_document(saved_native).checkpoint_music_modes == ((17, "restore"), (18, "keep"))
                else:
                    reopened = output / "mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", reopened)
                    assert saved.read_bytes() == reopened.read_bytes()
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-failure.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-checkpoint-music-policy.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output: Path):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-checkpoint-music-policy.json").read_text())
    archive, saved, desktop = (output / name for name in
                              ("adventure.zip", "checkpoint.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    watch = play_station(game, output / "checkpoint-music", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert watch["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-checkpoint-music-policy.json").write_text(json.dumps({
        **meta, **watch["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": run, "native": native}[sys.argv[1]](Path(sys.argv[2]))
