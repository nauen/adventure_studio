"""Use the ordinary inventory conditions for actual custody in Station 7."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_project import INVENTORY_GIVE_KIND, INVENTORY_RETURN_KIND, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project
from test_v6_inventory_custody_conditions import COUNT, HAS


ROOM, PANEL = "Service", "StatusPanel"
OWNER = "SpeakerRobot"
OWNER_NAME = "Wartungsroboter"
COUNT_COLOR, ITEM_COLOR = (138, 178, 67), (201, 88, 123)
ROOF, WALL, ICON = (400, 192), (400, 224), (537, 520)
CASES = (
    ("Open", "Anzahl im Inventar", COUNT, f"Inventaranzahl von {OWNER} == 1"),
    ("Close", "Im Inventar: Ersatzrelais (Relay)", HAS, f"Relay im Inventar von {OWNER}"),
)


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    room = next(item for item in doc.rooms if item.name == ROOM)
    pixels = (4 * room.geometry.room_width + 104, 20 * room.geometry.room_width + 104)
    indices = tuple(room.pixels[i] for i in pixels)
    assert len(set(indices)) == 2

    def change_color(raw, verb, index, rgb):
        return append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                    None, None, None, index, subtitle="#" + bytes(rgb).hex())

    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Gegenstand aufnehmen",
                               None, None, "Relay", None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", INVENTORY_GIVE_KIND,
                               OWNER, None, "Relay", None)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", INVENTORY_RETURN_KIND,
                               OWNER, None, "Relay", None)
    for index in indices:
        raw = change_color(raw, "LookAt", index, room.palette[index])
    for (verb, _, base, _), index, rgb in zip(CASES, indices, (COUNT_COLOR, ITEM_COLOR)):
        raw = change_color(raw, verb, index, rgb)
        # A player condition is the existing control; the author switches it
        # to an NPC with the ordinary condition form, rather than editing JSON.
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|{verb}", base, 1)
    return story, raw


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    source = output / "station-existing.studio.json"
    saved = output / "station-inventory-custody.studio.json"
    source.write_text(canonical_studio_project(story, raw))
    desired = raw
    for verb, _, base, _ in CASES:
        suffix = "|1" if base == HAS else "|1|=="
        desired = set_sequence_condition(desired, f"{ROOM}|{PANEL}|{verb}|{base}{suffix}",
                                         base + ":actor:" + OWNER, 1)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def choose(id, label, filter_options=False):
                scope = page.locator(f"#{id}")
                field = scope.get_by_role("combobox")
                expect(field).to_be_visible()
                if field.input_value() != label:
                    field.click()
                    if filter_options:
                        field.fill(label)
                        field.press("ArrowDown")
                    scope.get_by_role("option", name=label, exact=True).click()
                expect(field).to_have_value(label)

            try:
                open_project(page, path, width == 430)
                for verb, condition, base, updated_label in CASES:
                    prefix = f"{ROOM} / {PANEL} / {verb}"
                    orig_label = "Inventaranzahl == 1" if base == COUNT else "Relay im Inventar"
                    sequence = prefix + " [wenn " + (orig_label if width == 1440 else updated_label) + "]"
                    updated = prefix + " [wenn " + updated_label + "]"
                    choose("native-condition-sequence", sequence, filter_options=True)
                    expect(page.locator("#native-condition-selection textarea, #native-condition-selection input")).to_have_value(prefix)
                    expect(page.locator("#native-condition-object [role=combobox]")).to_have_value(condition)
                    owner = page.locator("#native-condition-box").get_by_role("combobox")
                    expect(owner).to_have_accessible_name("Inventar von")
                    if width == 1440:
                        expect(owner).to_have_value("Spielfigur")
                        choose("native-condition-box", OWNER_NAME)
                        page.locator("#native-condition-save").click()
                        expect(page.locator("#native-condition-sequence [role=combobox]")).to_have_value(updated)
                    expect(owner).to_have_value(OWNER_NAME)
                    owner.scroll_into_view_if_needed()
                    rect = owner.bounding_box()
                    assert rect and rect["width"] >= 24 and rect["height"] >= 24
                    assert rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == story and parse_document(stored_raw) == parse_document(desired)
                archive = output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    assert archive.read_bytes() == (output / "adventure-desktop.zip").read_bytes()
    with ZipFile(archive) as linked:
        doc = parse_document(linked.read("project.json").decode())
        saved_doc = parse_document(desired)
        for verb, _, _, _ in CASES:
            def relevant(document):
                return next(x.condition_native for x in document.interaction_sequences
                            if (x.room, x.hotspot_id, x.verb) == (ROOM, PANEL, verb))
            assert relevant(doc) == relevant(saved_doc) and relevant(doc).owner == OWNER
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-inventory-custody.json").write_text(json.dumps({
        "passed": True, "mobile_fresh_reopen": True, "desktop_mobile_byte_identical": True,
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
    }, indent=2) + "\n")


def witness(output, proc):
    def frame():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(name):
        _click(*{"Open": (232, 534), "Close": (232, 565), "Pull": (420, 562), "LookAt": (337, 534)}[name])
        time.sleep(.2)
        _click(*PANELS["status"][2])
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def wait(label, check):
        stop = time.monotonic() + 10
        while time.monotonic() < stop:
            actual = frame()
            if check(actual):
                actual.save(output / f"{label}.png")
                return
            time.sleep(.16)
        actual.save(output / f"{label}-failed.png")
        raise AssertionError(f"Native custody not observed: {label}")

    def condition(image, sample, color):
        return close_rgb(image.getpixel(sample), color, 10)

    def unheld(image):
        return not any((condition(image, ROOF, COUNT_COLOR), condition(image, WALL, ITEM_COLOR)))

    verb("Open")
    time.sleep(.6)
    verb("Close")
    time.sleep(.6)
    assert unheld(frame())  # neither guard reacts before native ownership changes
    frame().save(output / "unheld-both-guards.png")
    verb("Pull")
    time.sleep(1)
    verb("Open")
    wait("npc-count", lambda im: condition(im, ROOF, COUNT_COLOR) and not condition(im, WALL, ITEM_COLOR))
    verb("Close")
    wait("npc-item", lambda im: condition(im, ROOF, COUNT_COLOR) and condition(im, WALL, ITEM_COLOR)
         and not condition(im, ICON, (225, 80, 180)))
    verb("LookAt")
    wait("returned-to-player", lambda im: unheld(im) and condition(im, ICON, (225, 80, 180)))
    verb("Open")
    time.sleep(.6)
    verb("Close")
    time.sleep(.6)
    assert unheld(frame())  # the same item now held by Ego does not satisfy the NPC checks
    frame().save(output / "player-held-npc-guards-false.png")
    return {"actual_npc_inventory_count": True, "actual_held_item": True, "false_after_return": True}


def native(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    proof = json.loads((authored / "browser-inventory-custody.json").read_text())
    project, archive = authored / "station-inventory-custody.studio.json", authored / "adventure.zip"
    assert proof["passed"] and proof["mobile_fresh_reopen"] and proof["desktop_mobile_byte_identical"]
    assert sha256(project.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    for name, value in proof["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == value
    replay = play_station(game, output / "custody", game / "project.json",
                          service_check_only=True, service_observer=witness)
    assert replay["service_check_passed"] and all(replay["service_observation"].values())
    control = play_station(game, output / "both-endings", game / "project.json")
    assert control["passed"] and control["native_both_endings_same_visible_consequence"]
    assert control["native_checkpoint_unchanged"]
    (output / "native-inventory-custody.json").write_text(json.dumps({
        **proof, **replay["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
