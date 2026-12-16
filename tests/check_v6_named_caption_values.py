"""Author a real text value and use it in the current verb slot in stock ScummVM."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_live_caption import (
    CAPTION_APPLY_KIND, CAPTION_SET_KIND, ApplyCaptionValueStep, ClearCaptionValueStep, SetCaptionValueStep,
)
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_live_caption_scenario import ACTIONS, ACTION_LABEL, CAPTION, GREEN, PANEL, ROOM, VERB, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    for target, verb, kind, value in ACTIONS:
        [seq] = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, target, verb)]
        expected = (SetCaptionValueStep(CAPTION, value) if kind == CAPTION_SET_KIND else
                    ApplyCaptionValueStep(VERB, CAPTION) if kind == CAPTION_APPLY_KIND else
                    ClearCaptionValueStep(CAPTION))
        assert seq.steps == (expected,)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "caption.studio.json", "desktop.zip", "adventure.zip")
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

            def choose(widget, label, create=False, reselect=False):
                control = page.locator("#" + widget)
                field = control.get_by_role("combobox")
                expect(field).to_be_visible()
                if field.input_value() == label and not reselect:
                    return
                field.click()
                option = control.get_by_role("option", name=label, exact=True)
                if not option.is_visible():
                    field.fill(label)
                if create:
                    field.press("Enter")
                    field.press("Tab")
                else:
                    expect(option).to_be_visible()
                    option.click()
                expect(field).to_have_value(label)

            try:
                open_project(page, entry, width == 430)
                report = page.locator("#native-action-steps textarea")
                for index, (target, verb, kind, value) in enumerate(ACTIONS):
                    choose("native-hotspot", target)
                    if width == 1440:
                        choose("native-action-verb", verb)
                        choose("native-action-kind", kind)
                        if kind == CAPTION_APPLY_KIND:
                            choose("native-action-actor", CAPTION)
                            choose("native-action-target", ACTION_LABEL)
                        else:
                            expect(page.locator("#native-action-target")).to_contain_text("Name des Textwerts")
                            choose("native-action-target", CAPTION, create=index == 0, reselect=True)
                            if kind == CAPTION_SET_KIND:
                                page.locator("#native-action-subtitle textarea").fill(value)
                        page.locator("#native-action-add").click()
                        added = (f"{ACTION_LABEL} beschriften mit {CAPTION}" if kind == CAPTION_APPLY_KIND
                                 else f"{kind}: {CAPTION}")
                        expect(report).to_have_value(re.compile(re.escape(added)))
                    else:
                        choose("native-condition-sequence", f"{ROOM} / {target} / {verb} [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(CAPTION)))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, native = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(native).rooms == parse_document(raw).rooms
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
    (output / "browser-caption.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import Image, ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_cue_capture import VERBS

    def picture():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def label(stage):
        frame = picture()
        frame.save(output / f"{stage}-screen.png")
        # The native Close refresh can repaint through y575 on this fixture.
        # The only non-overlapping caption strip is y576–583, established by
        # comparing the captured full frames. Compare ink position, not color.
        area = frame.crop((210, 576, 281, 584))
        area.save(output / f"{stage}.png")
        plain = Image.new("RGB", area.size, frame.getpixel((300, 576)))
        return ImageChops.difference(area, plain).convert("L").point(lambda n: 255 if n > 8 else 0)

    def delta(a, b):
        return ImageChops.difference(a, b).histogram()[255]

    def act(verb, stage, panel="status"):
        x, y = PANELS[panel][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15",
             "mousedown", "1", "sleep", ".15", "mouseup", "1",
             "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15",
             "mousedown", "1", "sleep", ".15", "mouseup", "1",
             "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(1.7)
        return label(stage)

    first = label("original")
    blank = Image.new("L", first.size)
    assert delta(first, blank) >= 70, "The original caption must be visible"
    stored_a = act("Open", "first-stored")
    copied_a = act("Pull", "first-copy")
    stored_b = act("Close", "second-stored")
    copied_b = act("LookAt", "second-copy")
    cleared = act("Close", "storage-cleared", "alarm")
    copied_empty = act("LookAt", "cleared-caption")
    measured = (
        delta(first, stored_a), delta(stored_a, copied_a), delta(copied_a, stored_b),
        delta(copied_a, copied_b), delta(copied_b, cleared), delta(copied_empty, blank),
    )
    (output / "caption-ink-deltas.json").write_text(json.dumps(measured) + "\n")
    assert all(value < 15 for value in measured[::2]), measured
    assert measured[1] >= 70 and measured[3] >= 70 and measured[5] < 15, measured

    run(["xdotool", "key", "z", "sleep", ".25", "mousemove", *map(str, PANELS["status"][2]),
         "sleep", ".15", "mousedown", "1", "sleep", ".15", "mouseup", "1",
         "mousemove", "813", "232"], check=True, timeout=5)
    limit = time.monotonic() + 8
    while time.monotonic() < limit and not close_rgb(picture().getpixel((400, 192)), GREEN, 10):
        time.sleep(.08)
    assert close_rgb(picture().getpixel((400, 192)), GREEN, 10), "The unchanged action shortcut did not activate"
    return dict(first_store_preserves_caption=True, second_store_preserves_first_copy=True,
                both_copies_differ=True, clearing_preserves_second_copy=True,
                empty_copy_clears_caption=True, unchanged_shortcut=True)


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-caption.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "caption.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "caption", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-caption.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
