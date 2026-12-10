"""Normal Studio authoring and native save/readback of separate actor values."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_actor_local_value import ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_actor_local_value_scenario import PANEL, READBACK, ROOM, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "actor-values.studio.json", "desktop.zip", "adventure.zip")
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

            def number(widget, value):
                field = page.locator(f"#{widget} input")
                expect(field).to_be_visible()
                field.fill(str(value))
                field.press("Tab")
                expect(field).to_have_value(str(value))

            def author(actor, slot, kind, value):
                choose("native-action-kind", kind)
                choose("native-action-actor", actor)
                number("native-action-x", slot)
                if kind == ACTOR_VALUE_SET_KIND:
                    number("native-action-amount", value)
                else:
                    choose("native-action-target", f"Variable: {value}")
                page.locator("#native-action-add").click()
                expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(str(value))))

            try:
                open_project(page, entry, width == 430)
                choose("native-hotspot", PANEL)
                if width == 1440:
                    choose("native-action-verb", "Open")
                    for actor, slot, _, value in READBACK[:2]:
                        author(actor, slot, ACTOR_VALUE_SET_KIND, value)
                    choose("native-action-verb", "Pull")
                    for actor, slot, name, _ in READBACK:
                        author(actor, slot, ACTOR_VALUE_READ_KIND, name)
                    choose("native-hotspot", "AlarmPanel")
                    choose("native-action-verb", "Close")
                    author(READBACK[0][0], 1, ACTOR_VALUE_SET_KIND, 0)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                else:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                    report = page.locator("#native-action-steps textarea")
                    for _, _, name, _ in READBACK:
                        expect(report).to_have_value(re.compile(re.escape(name)))
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in LINKED}
    (output / "browser-actor-values.json").write_text(json.dumps({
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

    def act(verb, panel="status"):
        x, y = PANELS[panel][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(1.7)

    def verify_answer(label, positive):
        before = region()
        # Read the same interactive object, without waiting past the notice.
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS["LookAt"]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)
        limit = time.monotonic() + (10 if positive else 4)
        peak = 0
        while time.monotonic() < limit:
            after = region()
            delta = ImageChops.difference(before, after).convert("L")
            pixels = sum(delta.histogram()[35:])
            peak = max(peak, pixels)
            if positive and pixels >= 200:
                after.save(output / (label + ".png"))
                # Let the message get out of the way before the next action.
                end = time.monotonic() + 10
                while time.monotonic() < end:
                    if sum(ImageChops.difference(before, region()).convert("L").histogram()[35:]) < 40:
                        return pixels
                    time.sleep(.06)
                raise AssertionError(f"Native actor value answer did not clear: {label}")
            time.sleep(.06)
        if positive:
            after.save(output / (label + "-missing.png"))
            raise AssertionError(f"Native actor value answer not shown at {label}: {peak}")
        assert peak < 70, f"Native actor value answer should not be shown at {label}: {peak}"
        return peak

    from subprocess import Popen, STDOUT, TimeoutExpired
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_save_load_probe import (
        open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
        verify_save_menu_open,
    )

    def screenshot(label):
        path = output / f"{label}.png"
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").save(path)
        return path

    save_args = [arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")]
    assert len(save_args) == 1
    save = Path(save_args[0]) / "tentacle.s01"
    assert not save.exists()
    verify_answer("before-values", False)
    act("Open")
    act("Pull")
    written = verify_answer("three-values-read", True)
    act("Close")
    verify_answer("global-readbacks-cleared-before-saving", False)
    initial = screenshot("actor-values-before-menu")
    open_native_global_menu()
    time.sleep(2)
    menu = screenshot("actor-values-native-save-menu")
    verify_global_menu_ready(menu)
    verify_no_original_menu_behind_gmm(menu)
    verify_save_menu_open(initial, menu)
    _click(512, 367)
    time.sleep(2)
    verify_save_menu_open(menu, screenshot("actor-values-native-save-picker"))
    _click(298, 285)
    time.sleep(2)
    run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Station Figurenwerte"], check=True, timeout=10)
    _click(618, 414)
    limit = time.monotonic() + 10
    while not save.is_file() and time.monotonic() < limit:
        time.sleep(.1)
    assert save.is_file() and save.stat().st_size > 0, "ScummVM did not write its native slot"
    digest = sha256(save.read_bytes()).hexdigest()
    act("Close", "alarm")
    act("Pull")
    verify_answer("changed-actor-value-after-saving", False)
    args = [*process.args[:-1], "--save-slot=1", process.args[-1]]
    process.terminate()
    process.wait(timeout=10)
    with (output / "actor-values-native-reload.log").open("wb") as stream:
        process = Popen(args, stdout=stream, stderr=STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            limit = time.monotonic() + 12
            while time.monotonic() < limit:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if all(abs(a - b) <= 8 for a, b in zip(frame.getpixel((208, 224)), (80, 105, 125))):
                    frame.save(output / "actor-values-native-loaded-service.png")
                    break
                time.sleep(.15)
            else:
                raise AssertionError("The native slot did not restore Service")
            time.sleep(2)
            verify_answer("loaded-readbacks-are-still-clear", False)
            act("Pull")
            loaded = verify_answer("actor-values-after-loading", True)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    assert sha256(save.read_bytes()).hexdigest() == digest
    return {"read_before_save_pixels": written, "read_after_load_pixels": loaded,
            "saved_globals_cleared": True, "actor_locals_changed_after_save": True,
            "native_save_sha256": digest}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-actor-values.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "actor-values.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "actor-values", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-values.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
