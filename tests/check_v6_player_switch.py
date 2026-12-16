"""Switch to a different room's playable figure via ordinary Studio actions."""
import json
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_player_switch import ORIGINAL_PLAYER, SWITCH_PLAYER_KIND, SwitchPlayerStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

STEPS = (("Service", "StatusPanel", "Pilotin", "SpeakerPilot"),
         ("Airlock", "WindowPanel", "Ursprüngliche Spielfigur", ORIGINAL_PLAYER))


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Gegenstand aufnehmen",
                               None, None, "Relay", None)
    return story, raw


def browser(output, source_fixture=seed, *, verify_mobile_save=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    story, raw = source_fixture()
    source = output / "seed.studio.json"
    saved = output / "authored.studio.json"
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                for room, hotspot, label, name in STEPS:
                    select(page, "native-room", room)
                    select(page, "native-hotspot", hotspot)
                    state = page.locator("#native-action-steps textarea")
                    ready = re.compile(SWITCH_PLAYER_KIND + ": " + (
                        "ursprüngliche Spielfigur" if name == ORIGINAL_PLAYER else name))
                    if width == 1440:
                        select(page, "native-action-verb", "Close")
                        select(page, "native-action-kind", SWITCH_PLAYER_KIND)
                        select(page, "native-action-actor", label)
                        page.locator("#native-action-add").click()
                    else:
                        select(page, "native-condition-sequence", f"{room} / {hotspot} / Close [sonst/immer]")
                    expect(state).to_have_value(ready)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    current = {(s.room, s.hotspot_id): step.actor_id
                               for s in parse_document(saved_raw).interaction_sequences
                               for step in s.steps if isinstance(step, SwitchPlayerStep)}
                    assert current == {(r, h): name for r, h, _, name in STEPS}
                elif verify_mobile_save:
                    mobile = output / "mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert mobile.read_bytes() == saved.read_bytes()
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    from adventure_studio.scumm_dialogue_probe import _click, _walk_click
    from adventure_studio.scumm_launch import INVENTORY_REGION, close_rgb
    from adventure_studio.scumm_station_probe import (
        ITEMS, PANELS, PILOT_RGB, ROOM_COLORS, WINDOW_CLICK, _measure, run as station,
    )
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        def activate(verb, center):
            _click(*VERBS[verb])
            _click(*center)

        def state(room, has_relay, pilot=None):
            def observe(image):
                relay = _measure(image, INVENTORY_REGION, ITEMS["relay"][0])[0]
                actor_px, x = _measure(image, (192, 390, 832, 488), PILOT_RGB)
                same_room = close_rgb(image.getpixel((208, 224)), ROOM_COLORS[room], 8)
                return (same_room and (relay >= 150 if has_relay else relay < 10)
                        and (pilot is None or (actor_px >= 250 and x is not None and pilot(x))),
                        {"room": room, "relay_pixels": relay, "pilot_pixels": actor_px, "pilot_x": x})
            return observe

        activate("Open", PANELS["status"][2])
        hero = await_measure(folder, process, "hero-has-relay", state("service", True))
        activate("Close", PANELS["status"][2])
        arrived = await_measure(folder, process, "pilot-keeps-position", state("airlock", False, lambda n: 91 < n < 118))
        _walk_click(536, 450)
        moved = await_measure(folder, process, "pilot-direct-control", state("airlock", False, lambda n: n > 144))
        activate("Close", WINDOW_CLICK)
        restored = await_measure(folder, process, "hero-inventory-restored", state("service", True))
        return {"hero": hero, "pilot_before_walk": arrived, "pilot_after_walk": moved, "returned": restored}

    archive = output / "game-430.zip"
    game = extract(archive, output / "linked")
    observed = station(game, output / "observation", game / "project.json", service_observer=witness, service_check_only=True)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "player-switch.json").write_text(json.dumps({
        "passed": True, **observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    (native if "--native" in sys.argv[2:] else browser)(output)
