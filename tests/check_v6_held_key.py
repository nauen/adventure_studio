"""One real editor action reads a held key, not an action bound to the key."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_held_key import HELD_KEY_ACTION, HELD_KEY_NAMES, HeldKeySample
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_held_key_scenario import KEY, PANEL, ROOM, VALUE, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    action, = (seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Open"))
    from adventure_studio.scumm_project import DelayStep
    assert action.steps == (DelayStep(3), HeldKeySample(VALUE, HELD_KEY_NAMES[KEY])), action.steps


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "held-key.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, source, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def choose(widget, label):
                control = page.locator("#" + widget)
                field = control.get_by_role("combobox")
                expect(field).to_be_visible()
                if field.input_value() == label:
                    return
                field.click(no_wait_after=True)
                option = control.get_by_role("option").filter(has_text=label)
                if not option.count():
                    field.press("Control+a")
                    field.press_sequentially(label, delay=8)
                option.click(no_wait_after=True)
                expect(field).to_have_value(label)

            try:
                open_project(page, entry, width == 430)
                choose("native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    choose("native-action-verb", "Open")
                    choose("native-action-kind", HELD_KEY_ACTION)
                    choose("native-action-target", f"Variable: {VALUE}")
                    choose("native-action-actor", KEY)
                    page.locator("#native-action-add").click()
                    expect(report).to_have_value(re.compile(re.escape(KEY)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    prove_model(native)
                else:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(KEY)))
                    choose("native-action-step-pick", f"2. {HELD_KEY_ACTION}: {KEY} → {VALUE}")
                    expect(page.locator("#native-action-actor").get_by_role("combobox")).to_have_value(KEY)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        prove_model(bundle.read("project.json").decode())
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in LINKED}
    (output / "browser-held-key.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_cue_capture import VERBS

    def region():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop((410, 290, 785, 322))

    def act(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def await_frame(test, label):
        started = time.monotonic()
        while time.monotonic() - started < 12:
            frame = region()
            if test(frame):
                return frame
            time.sleep(.06)
        region().save(output / (label + "-missing.png"))
        raise AssertionError(f"Held-key witness did not reach {label}")

    def marker(label):
        base = region()
        def delta(frame):
            diff = ImageChops.difference(base, frame).convert("L")
            return diff.point(lambda value: 255 if value >= 35 else 0)
        act("LookAt")
        visible = await_frame(lambda frame: delta(frame).histogram()[255] >= 180, label)
        visible.save(output / (label + ".png"))
        await_frame(lambda frame: delta(frame).histogram()[255] < 16, label + "-clear")
        return delta(visible)

    act("Open")
    time.sleep(4.2)
    before = marker("released-before")
    act("Open")
    # Open is delivered before the key is held. During its authored delay,
    # keep Shift+A physically down until the script has sampled it.
    run(["xdotool", "keydown", "Shift_L", "keydown", "a"], check=True, timeout=5)
    try:
        time.sleep(4.2)
    finally:
        run(["xdotool", "keyup", "a", "keyup", "Shift_L"], check=True, timeout=5)
    held = marker("while-key-was-held")
    act("Open")
    time.sleep(4.2)
    after = marker("released-after")

    assert ImageChops.difference(before, held).getbbox() is not None, "holding the key had no visible effect"
    assert ImageChops.difference(before, after).getbbox() is None, "the release was not observed on resampling"
    return {"held_differs": True, "released_matches_initial": True,
            "released_pixels": before.histogram()[255], "held_pixels": held.histogram()[255]}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-held-key.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "held-key.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    proof = play_station(game, output / "held-key", game / "project.json", service_observer=observe, service_check_only=True)
    assert proof["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-held-key.json").write_text(json.dumps({
        **meta, **proof["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
