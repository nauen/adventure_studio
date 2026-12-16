"""Normal Studio and stock-runtime witness for an actor initialized in another room."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_actor_local_value import (
    ACTOR_VALUE_READ_KIND, ACTOR_VALUE_SET_KIND, ActorLocalReadStep, ActorLocalValue, ActorLocalWriteStep,
)
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_remote_actor_value_scenario import DESTINATION, PANEL, READBACK, REMOTE, ROOM, WRITTEN, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    actual = [a for a in doc.actors if a.id == REMOTE]
    assert len(actual) == 1 and actual[0].room == DESTINATION and DESTINATION != ROOM
    for verb, step in (("Open", ActorLocalWriteStep(ActorLocalValue(REMOTE, 1), WRITTEN)),
                       ("Pull", ActorLocalReadStep(ActorLocalValue(REMOTE, 1), READBACK))):
        [matching] = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, verb)]
        assert matching.steps == (step,)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    seedfile, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "remote-actor.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = seed()
    seedfile.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, seedfile, desktop), (430, saved, mobile)):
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

            try:
                open_project(page, entry, width == 430)
                choose("native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                for verb, kind in (("Open", ACTOR_VALUE_SET_KIND), ("Pull", ACTOR_VALUE_READ_KIND)):
                    if width == 1440:
                        choose("native-action-verb", verb)
                        choose("native-action-kind", kind)
                        choose("native-action-actor", REMOTE)
                        number("native-action-x", 1)
                        if verb == "Open":
                            number("native-action-amount", WRITTEN)
                        else:
                            choose("native-action-target", f"Variable: {READBACK}")
                        page.locator("#native-action-add").click()
                    else:
                        choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                        expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(REMOTE)
                    expect(report).to_have_value(re.compile(REMOTE))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    prove_model(native)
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
    (output / "browser-remote-actor.json").write_text(json.dumps({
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
        frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        assert all(abs(a - b) <= 8 for a, b in zip(frame.getpixel((208, 224)), (80, 105, 125)))
        return frame.crop((410, 290, 785, 322))

    def clicks(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def verify_answer(label, positive):
        before = region()
        clicks("LookAt")
        limit = time.monotonic() + (10 if positive else 4)
        peak = 0
        while time.monotonic() < limit:
            after = region()
            delta = ImageChops.difference(before, after).convert("L")
            pixels = sum(delta.histogram()[35:])
            peak = max(peak, pixels)
            if positive and pixels >= 200:
                after.save(output / (label + ".png"))
                end = time.monotonic() + 10
                while time.monotonic() < end:
                    if sum(ImageChops.difference(before, region()).convert("L").histogram()[35:]) < 40:
                        return pixels
                    time.sleep(.06)
                raise AssertionError(f"Native remote value answer did not clear: {label}")
            time.sleep(.06)
        if positive:
            after.save(output / (label + "-missing.png"))
            raise AssertionError(f"Native remote value answer not shown at {label}: {peak}")
        assert peak < 70, f"Native remote value answer should not be shown at {label}: {peak}"
        return peak

    clicks("Pull")
    time.sleep(1.7)
    before = verify_answer("remote-before-write", False)
    clicks("Open")
    time.sleep(1.7)
    clicks("Pull")
    time.sleep(1.7)
    edited = verify_answer("remote-read-without-room-change", True)
    clicks("Close")
    time.sleep(1.7)
    reset = verify_answer("cleared-global-remote-value", False)
    clicks("Pull")
    time.sleep(1.7)
    reread = verify_answer("reread-remote-value", True)
    return dict(pre_write_pixels=before, written_pixels=edited, global_reset_pixels=reset,
                reread_pixels=reread, remained_in_service=True)


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-remote-actor.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "remote-actor.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "remote-actor", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-remote-actor.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
