"""Reopen and play a truly removed, then restored ordinary action slot."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_custom_verbs import ACTION_BAR_SLOT_LABELS, ActionBarSlotStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
SCAN, CHECK = "Scannen", "Pruefen"
SCAN_ID = "ASCustomVerb0"
DARK, GREEN, CYAN = (39, 49, 62), (138, 178, 67), (48, 250, 240)
LINKED = ("tentacle.000", "tentacle.001", "project.json")
ACTIONS = (("Open", ACTION_BAR_SLOT_LABELS["remove"]), ("Close", ACTION_BAR_SLOT_LABELS["restore"]))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, a = save_custom_verb(raw, None, SCAN, 10, 192, ord("z"))
    raw, b = save_custom_verb(raw, None, CHECK, 75, 192, ord("v"))
    assert a == SCAN_ID
    for verb, hex_color in ((a, "#8ab243"), (b, "#30faf0"), ("Pull", "#27313e")):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle=hex_color)
    return story, raw


def verify_fields(raw):
    for trigger, label in ACTIONS:
        assert sequence_step_fields(raw, f"{ROOM}|{PANEL}|{trigger}", 0)[:4] == (
            label, None, None, "verb:" + SCAN_ID,
        )
    project = parse_document(raw)
    assert [(verb.label, verb.key) for verb in project.custom_verbs] == [(SCAN, ord("z")), (CHECK, ord("v"))]
    assert [step.operation for seq in project.interaction_sequences for step in seq.steps
            if isinstance(step, ActionBarSlotStep)] == ["remove", "restore"]


def download_game(page, path):
    widget = page.locator("#native-game-export-file")
    anchor = widget.locator("a[download]").first
    old = anchor.get_attribute("href") if anchor.count() else None
    page.locator("#native-game-export-button").click()
    result = page.wait_for_function("""old => {
        const widget = document.querySelector('#native-game-export-file');
        if (!widget) return false;
        const link = widget.querySelector('a[download]');
        if (link && link.getAttribute('href') !== old) return 'ready';
        if ([...widget.querySelectorAll('*')].some(item =>
            !item.children.length && item.textContent.trim() === 'Error')) return 'error';
        return false;
    }""", arg=old, timeout=240000).json_value()
    assert result == "ready", "The native export displayed an error; see gradio.log."
    with page.expect_download() as downloaded:
        anchor.click()
    downloaded.value.save_as(str(path))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "action-bar.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = fixture()
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 executable_path=os.environ.get("TEST_CHROME_PATH"), args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                for verb, label in ACTIONS:
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", label)
                        select(page, "native-action-target", SCAN)
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(label + ": " + SCAN)))
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value(SCAN)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    reopened_story, native = parse_studio_project(saved.read_text())
                    assert reopened_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    verify_fields(native)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()
    assert digest(desktop) == digest(mobile)
    with ZipFile(mobile) as game:
        verify_fields(game.read("project.json").decode())
        hashes = {name: sha256(game.read(name)).hexdigest() for name in LINKED}
    (output / "browser-live-action-bar.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": digest(mobile), "saved_sha256": digest(saved),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_authored_animation_marker import click

    button = {"Open": (230, 534), "Close": (232, 565), "Pull": (420, 562), "Scan": (236, 577)}
    roof, scan, check = (400, 192), (210, 572, 281, 584), (342, 572, 413, 584)
    ink = (123, 68, 180)

    def picture():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def key(name):
        run(["xdotool", "key", name], check=True, timeout=5)

    def act(verb):
        if verb in button:
            click(button[verb])
        else:
            key(verb)
        click(PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def wait(label, predicate):
        end = time.monotonic() + 8
        while time.monotonic() < end:
            image = picture()
            if predicate(image):
                image.save(output / (label + ".png"))
                return
            time.sleep(.08)
        picture().save(output / (label + "-missing.png"))
        raise AssertionError(f"Native action bar did not reach {label}")

    def color(expected):
        return lambda image: close_rgb(image.getpixel(roof), expected, 10)

    def marks(image, region):
        colors = image.crop(region).getcolors(1000)
        return sum(count for count, value in colors if close_rgb(value, ink, 10))

    def menu(present):
        return lambda image: (marks(image, scan) >= 70 if present else marks(image, scan) <= 3) and marks(image, check) >= 70

    def reject(verb, label):
        act(verb)
        end = time.monotonic() + .75
        while time.monotonic() < end:
            assert color(DARK)(picture()), f"A removed action still ran: {label}"
            time.sleep(.08)

    wait("both-actions-visible", menu(True))
    act("Scan")
    wait("mouse-before-removal", color(GREEN))
    act("Pull")
    wait("neutral-before-removal", color(DARK))
    act("Open")
    wait("slot-absent-other-action-visible", menu(False))
    reject("Scan", "mouse")
    reject("z", "keyboard")
    act("v")
    wait("other-action-still-works", color(CYAN))
    act("Pull")
    wait("neutral-before-return", color(DARK))
    # Room entry redraws the bar. It must not recreate a removed slot.
    key("w")
    click((240, 400))
    wait("returned-to-control", lambda image: close_rgb(image.getpixel((208, 224)), (65, 88, 120), 10))
    key("w")
    click((768, 400))
    wait("back-in-service-slot-still-absent",
         lambda image: close_rgb(image.getpixel((208, 224)), (80, 105, 125), 10) and menu(False))
    act("Close")
    wait("slot-restored-from-project-definition", menu(True))
    act("Scan")
    wait("mouse-after-restore", color(GREEN))
    act("Pull")
    wait("neutral-before-restored-key", color(DARK))
    act("z")
    wait("shortcut-after-restore", color(GREEN))
    return {"removed_from_bar": True, "removed_click_and_key_rejected": True,
            "other_action_unchanged": True, "not_recreated_on_room_return": True,
            "mouse_and_shortcut_after_restore": True}


def native(output):
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-live-action-bar.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "action-bar.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    data = bytes(b ^ 0x69 for b in (game / "tentacle.001").read_bytes())
    # The ResRoom helper is a linked global SCRP, not a local LSCR.
    # Require the adjacent native setCurrentVerb and delete subcommands.
    assert any(chunk.tag == "SCRP" and bytes.fromhex("9e c4 9e 83") in data[chunk.offset + 8:chunk.end]
               for chunk in _descendants(parse_chunks(data))), "Native killVerb not linked"
    proof = play_station(game, output / "action-slots", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-live-action-bar.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "native_kill_verb_opcode": "9e83",
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
