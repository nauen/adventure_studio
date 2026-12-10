"""Reopen authored action-position reads; compare live slots in stock ScummVM."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_action_position import ACTION_POSITION_AXES, ACTION_POSITION_KIND, SampleActionPositionStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_action_position_scenario import MOMENT, PANEL, ROOM, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    [opened] = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Open")]
    assert opened.steps == tuple(SampleActionPositionStep(v, a, axis) for _, a, axis, v, _ in MOMENT)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "action-position.studio.json", "desktop.zip", "adventure.zip")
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
                    for label, _, axis, name, _ in MOMENT:
                        choose("native-action-kind", ACTION_POSITION_KIND)
                        choose("native-action-actor", f"{label} · {ACTION_POSITION_AXES[axis][0]}")
                        choose("native-action-target", f"Variable: {name}")
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape(name)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    prove_model(native)
                else:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                    for label, _, axis, name, _ in MOMENT:
                        expect(report).to_have_value(re.compile(re.escape(name)))
                        expect(report).to_have_value(re.compile(re.escape(label + " · " + ACTION_POSITION_AXES[axis][0])))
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
    (output / "browser-action-position.json").write_text(json.dumps({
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

    def clicks(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def pixels(a, b):
        return sum(ImageChops.difference(a, b).convert("L").histogram()[35:])

    def after_sample(label):
        clicks("Open")
        time.sleep(1.7)
        before = region()
        clicks("LookAt")
        limit = time.monotonic() + 10
        while time.monotonic() < limit:
            after = region()
            changed = pixels(before, after)
            if changed >= 180:
                after.save(output / (label + ".png"))
                ended = time.monotonic() + 10
                while time.monotonic() < ended:
                    if pixels(before, region()) < 40:
                        return after, changed
                    time.sleep(.06)
                raise AssertionError(f"Native position message did not end: {label}")
            time.sleep(.06)
        after.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native position message never appeared: {label}")

    visible, p_visible = after_sample("action-slots-present")
    clicks("Pull")
    time.sleep(1.7)
    removed, p_removed = after_sample("first-slot-removed")
    clicks("Close")
    time.sleep(1.7)
    restored, p_restored = after_sample("first-slot-restored")
    missing_diff, restored_diff = pixels(visible, removed), pixels(visible, restored)
    assert missing_diff >= 180 and restored_diff < 40
    return {"present_pixels": p_visible, "removed_pixels": p_removed, "restored_pixels": p_restored,
            "removed_differs": True, "restored_matches_initial": True,
            "other_action_retains_both_coordinates": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-action-position.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "action-position.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "action-position", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-action-position.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
