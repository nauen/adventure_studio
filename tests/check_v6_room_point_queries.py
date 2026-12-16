"""One Studio authoring and native replay for the three room-area lookups."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_box_queries import ROOM_BOX_ACTIONS, RoomBoxQuery, SampleRoomBoxStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_room_box_query_scenario import EXPECTED_READINGS, PANEL, ROOM, seed

LABELS = {kind: name for name, kind in ROOM_BOX_ACTIONS.items()}
LINKED = ("project.json", "tentacle.000", "tentacle.001")


def proof_fields(raw):
    doc = parse_document(raw)
    authored = tuple(step for item in doc.interaction_sequences if (item.room, item.hotspot_id, item.verb)
                     == (ROOM, PANEL, "Open") for step in item.steps)
    want = tuple(SampleRoomBoxStep(name, RoomBoxQuery(mode, point, box))
                 for mode, point, box, name, _ in EXPECTED_READINGS)
    assert authored == want, authored


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "room-point.studio.json", "desktop.zip", "adventure.zip")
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

            try:
                open_project(page, entry, width == 430)
                choose("native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    choose("native-action-verb", "Open")
                    for mode, point, box, name, _ in EXPECTED_READINGS:
                        choose("native-action-kind", LABELS[mode])
                        choose("native-action-target", f"Variable: {name}")
                        if box is not None:
                            choose("native-action-actor", f"{ROOM} / {box}")
                        if point is not None:
                            number("native-action-x", point[0])
                            number("native-action-y", point[1])
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape("→ " + name)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    proof_fields(native)
                else:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                    for _, _, _, name, _ in EXPECTED_READINGS:
                        expect(report).to_have_value(re.compile(re.escape("→ " + name)))
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        proof_fields(bundle.read("project.json").decode())
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in LINKED}
    (output / "browser-room-point.json").write_text(json.dumps({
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
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop((410, 286, 804, 332))

    def act(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def peak_after_input(baseline, positive):
        deadline = time.monotonic() + (10 if positive else 4)
        counts = []
        while time.monotonic() < deadline:
            image = region()
            delta = ImageChops.difference(baseline, image).convert("L")
            count = sum(delta.histogram()[35:])
            counts.append(count)
            if positive and count >= 200:
                image.save(output / "visible-checked-room-query.png")
                return count
            time.sleep(.06)
        if positive:
            image.save(output / "missing-room-query.png")
            raise AssertionError(f"Native room query answer not shown; peak {max(counts, default=0)}")
        return max(counts, default=0)

    baseline = region()
    act("LookAt")
    before = peak_after_input(baseline, False)
    assert before < 70, f"Room query answer visible before the samples: {before}"
    act("Open")
    time.sleep(1.7)  # Let the normal sentence dispatcher finish before issuing LookAt.
    baseline = region()
    act("LookAt")
    after = peak_after_input(baseline, True)
    return {"before_pixels": before, "after_pixels": after, "all_six_readings_required": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-room-point.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "room-point.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "point-query", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-room-point.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
