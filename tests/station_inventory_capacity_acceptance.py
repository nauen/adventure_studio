"""Use the normal Studio to add the 21st pickup, then prove it in stock ScummVM."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_inventory_capacity import inventory_link_options
from adventure_studio.scumm_native_predicates import INVENTORY_COUNT_TARGET
from adventure_studio.scumm_project import PickupObjectStep, parse_document
from adventure_studio import scumm_station_probe as station_probe
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.story import Item, Placement, verify_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project, set_sequence_condition
from examples.build_station import EXAMPLE, author_project
from probe_v6_linker_inventory_capacity import PANEL, ROOM, witness


ITEMS = tuple(f"KitSample{i:02d}" for i in range(1, 22))
KIND = "Gegenstand aufnehmen"


def fixture():
    original = parse_story_document(EXAMPLE.read_text())
    story = replace(original,
                    items=(*original.items, *(Item(name, f"Kit item {i + 1}", "Optional kit part.", ROOM,
                                                  keep_unreferenced=True) for i, name in enumerate(ITEMS))),
                    placements=(*original.placements, *(Placement(name, 122 + (i % 7) * 18, 52 + (i // 7) * 19)
                                                         for i, name in enumerate(ITEMS))))
    assert verify_story(story) == verify_story(original)
    with TemporaryDirectory() as work:
        story_raw, raw = parse_studio_project(author_project(canonical_story_json(story), Path(work)))
    for name in ITEMS[:-1]:
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None, name, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#8ab243")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", INVENTORY_COUNT_TARGET, 21, ">=")
    return story_raw, raw


def route(document):
    seq, = (seq for seq in document.interaction_sequences
            if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Pull"))
    return tuple(step.hotspot_id for step in seq.steps if isinstance(step, PickupObjectStep))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story_raw, raw = fixture()
    source = output / "station-existing.studio.json"
    saved = output / "station-large-inventory.studio.json"
    source.write_text(canonical_studio_project(story_raw, raw))
    assert route(parse_document(raw)) == ITEMS[:-1]

    def filtered(page, element, label):
        scope = page.locator(f"#{element}")
        field = scope.get_by_role("combobox")
        expect(field).to_be_visible()
        if field.input_value() != label:
            field.click()
            field.fill(label)
            field.press("ArrowDown")
            scope.get_by_role("option", name=label, exact=True).click()
        expect(field).to_have_value(label)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda request: request.abort())
            try:
                open_project(page, path, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "native-action-verb", "Pull")
                steps = page.locator("#native-action-steps textarea, #native-action-steps input")
                if width == 1440:
                    filtered(page, "native-action-kind", KIND)
                    filtered(page, "native-action-target", f"Objekt: {ITEMS[-1]}")
                    page.locator("#native-action-add").click()
                else:
                    filtered(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                expect(steps).to_have_value(re.compile(rf"21\. Inventar: {ITEMS[-1]} aufnehmen"))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == story_raw and route(parse_document(stored_raw)) == ITEMS
                archive = output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "adventure-desktop.zip").read_bytes() == archive.read_bytes()
    with ZipFile(archive) as linked:
        doc = parse_document(linked.read("project.json").decode())
        assert route(doc) == ITEMS
        plan = inventory_link_options(doc.rooms)
        assert plan == ["-max-inventory", "24"], plan
        index = bytes(v ^ 0x69 for v in linked.read("tentacle.000"))
        limits, = (c for c in parse_chunks(index) if c.tag == "MAXS")
        assert int.from_bytes(index[limits.offset + 24: limits.offset + 26], "little") == int(plan[1])
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-inventory-capacity.json").write_text(json.dumps({
        "passed": True, "desktop_mobile_byte_identical": True, "max_inventory": int(plan[1]),
        "saved_sha256": digest(saved), "archive_sha256": digest(archive), "linked_sha256": hashes,
    }, indent=2) + "\n")


def native(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    inputs = json.loads((authored / "browser-inventory-capacity.json").read_text())
    assert inputs["passed"] and inputs["desktop_mobile_byte_identical"]
    archive = authored / "adventure.zip"
    assert digest(archive) == inputs["archive_sha256"]
    assert digest(authored / "station-large-inventory.studio.json") == inputs["saved_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("project.json", "story.json", "game-goal.json", "tentacle.000", "tentacle.001"):
            (game / name).write_bytes(linked.read(name))
    for name, value in inputs["linked_sha256"].items():
        assert digest(game / name) == value
    proof = play_station(game, output / "inventory-proof", game / "project.json",
                         service_check_only=True, service_observer=lambda folder, proc: witness(
                             folder, proc, sample=(616, 520), prior_after_pickup=(245, 100, 60)))
    assert proof["service_check_passed"] and proof["service_observation"]["at_least_21_held"]
    # The Story palette deliberately assigns distinct borders by pickup
    # order; adding twenty-one before the Reactor changes Coolant's
    # authored border color. Keep the existing visual/behavioral regression
    # with the exact native project's marker colors; never change the game.
    doc = parse_document((game / "project.json").read_text())
    colors = {spot.id.lower(): room.palette[spot.sprite_pixels[0]]
              for room in doc.rooms for spot in room.hotspots
              if spot.pickup and spot.id.lower() in station_probe.ITEMS}
    assert colors.keys() == station_probe.ITEMS.keys()
    assert len(set(colors.values())) == len(colors)
    markers = {name: (colors[name], *fields[1:]) for name, fields in station_probe.ITEMS.items()}
    with patch.object(station_probe, "ITEMS", markers):
        end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"]
    assert end["native_checkpoint_unchanged"]
    (output / "native-inventory-capacity.json").write_text(json.dumps({
        **inputs, "at_least_21_held": True, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
