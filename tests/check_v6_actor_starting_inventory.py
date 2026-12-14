"""Author distinct initial inventories in Studio and observe actual SCUMM v6."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_player_switch import ORIGINAL_PLAYER, SWITCH_PLAYER_KIND
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from adventure_studio.studio_service import add_room_item, change_position
from examples.build_station import EXAMPLE, author_project

HERO = ("Control", "HeroBadge", "Startmarke", 80, (246, 40, 239))
PILOT = ("Service", "PilotPass", "Flugpass", 112, (32, 248, 140))
PILOT_ID, PILOT_LABEL = "SpeakerPilot", "Pilotin"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # New story items can rotate automatic placeholder colors. Keep the
    # actual Station reference pickup artwork, whose pixels are gameplay
    # markers in the existing end-to-end replay.
    stock_pickups = {item.id: item.sprite_pixels for room in parse_document(raw).rooms
                     for item in room.hotspots if item.pickup}
    for room, item, name, x, _ in (HERO, PILOT):
        story = add_room_item(story, room, item, name, "Optionaler Testgegenstand", "pickup").story_json
        story = change_position(story, item, x, 64).story_json
    doc = parse_document(compose_story_project(story, raw))
    colors = {HERO[1]: HERO[4], PILOT[1]: PILOT[4]}
    rooms = []
    for room in doc.rooms:
        palette = (*room.palette, *colors.values())
        spots = tuple(replace(spot, sprite_pixels=bytes([palette.index(colors[spot.id])]) *
                              (spot.width * spot.height), authored_sprite=True)
                      if spot.id in colors else replace(spot, sprite_pixels=stock_pickups[spot.id], authored_sprite=True)
                      if spot.id in stock_pickups else spot for spot in room.hotspots)
        rooms.append(replace(room, palette=palette, hotspots=spots))
    raw = canonical_json(replace(doc, rooms=tuple(rooms)))
    for room, target, actor in (("Service", "StatusPanel", PILOT_ID),
                                ("Airlock", "WindowPanel", ORIGINAL_PLAYER)):
        raw = append_sequence_step(raw, room, target, "Close", SWITCH_PLAYER_KIND,
                                   actor, None, None, None)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    story, raw = seed()
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                tab = page.get_by_role("tab", name="Gegenstände", exact=True)
                if width == 430 and not tab.is_visible():
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Gegenstände", exact=True).click()
                else:
                    tab.click()
                report = page.locator("#starting-inventory-report")
                field = page.locator("#starting-inventory-items")
                for owner, item in (("Erste Spielfigur", HERO), (PILOT_LABEL, PILOT)):
                    room, _, label, _, _ = item
                    select(page, "starting-inventory-owner", owner)
                    label = f"{label} ({room})"
                    message = "Gespeichertes Startinventar: " + label
                    if width == 1440:
                        expect(report).to_have_text("Gespeichertes Startinventar: leer.")
                        field.get_by_role("combobox").click()
                        field.get_by_role("option", name=label, exact=True).click()
                        page.locator("#starting-inventory-save").click()
                    expect(report).to_have_text(message)
                    if owner == PILOT_LABEL:
                        field.get_by_role("combobox").click()
                        expect(field.get_by_role("option", name="Startmarke (Control)", exact=True)).to_have_count(0)
                        field.get_by_role("combobox").press("Escape")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    mobile = output / "mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert saved.read_bytes() == mobile.read_bytes()
                if os.environ.get("CHECK_EDITOR_ONLY") != "1":
                    native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                    if width == 430 and not native.is_visible():
                        page.get_by_role("button", name="More tabs", exact=True).click()
                        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                    else:
                        native.click()
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    authored, native = parse_studio_project(saved.read_text())
    assert authored == story
    doc = parse_document(native)
    assert doc.starting_inventory == ("Control::HeroBadge", "Service::PilotPass")
    assert dict(doc.starting_inventory_owners) == {"Service::PilotPass": PILOT_ID}


def native(output):
    from PIL import Image
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_launch import INVENTORY_REGION, close_rgb
    from adventure_studio.scumm_station_probe import PANELS, ROOM_COLORS, WINDOW_CLICK, _measure, run as station
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure
    from replay_station_cue_capture import VERBS

    def scene_sprite(image, item):
        x = item[3]
        return _measure(image, (192 + 2*x, 184 + 128, 224 + 2*x, 216 + 128), item[4])[0]

    def observe(room, expected_pilot):
        def frame(image):
            hero = _measure(image, INVENTORY_REGION, HERO[4])[0]
            pilot = _measure(image, INVENTORY_REGION, PILOT[4])[0]
            same_room = close_rgb(image.getpixel((208, 224)), ROOM_COLORS[room], 8)
            sprite = scene_sprite(image, PILOT) if room == "service" else None
            expected = (pilot > 150 and hero < 10) if expected_pilot else (hero > 150 and pilot < 10)
            return same_room and expected and (sprite is None or sprite < 10), {
                "room": room, "hero_badge_pixels": hero, "pilot_pass_pixels": pilot,
                "pilot_pass_world_pixels": sprite,
            }
        return frame

    def activate(center):
        _click(*VERBS["Close"])
        time.sleep(.15)
        _click(*center)

    def witness(folder, process):
        with Image.open(folder / "scummvm-control.png") as original:
            frame = original.convert("RGB")
            hero_world = scene_sprite(frame, HERO)
            assert hero_world < 10, "Startmarke remained on the Control room floor"
        before = await_measure(folder, process, "hero-start-only", observe("service", False))
        activate(PANELS["status"][2])
        pilot = await_measure(folder, process, "pilot-start-only", observe("airlock", True))
        activate(WINDOW_CLICK)
        restored = await_measure(folder, process, "restored-hero", observe("service", False))
        return {"hero": before, "pilot": pilot, "after_return": restored,
                "hero_badge_world_at_start": hero_world}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = station(game, output / "observation", game / "project.json", service_observer=witness,
                       service_check_only=True)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "actor-starting-inventory.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.*")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    (native if "--native" in sys.argv[2:] else browser)(output)
