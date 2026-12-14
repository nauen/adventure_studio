"""Measure a left-aligned text boundary after changing the active player."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import THOUGHT_KIND, append_sequence_step, replace_sequence_step, sequence_step_fields
from check_v6_player_switch import STEPS as SWITCHES, seed as station_seed

THOUGHT = "Alles bereit."
SPEECH = "Check all the airlock control panels before opening the hatch."
POINT = (112, 52)
RIGHT = 198
LINES = (("Service", "StatusPanel", "LookAt", THOUGHT_KIND, THOUGHT, None),
         ("Airlock", "WindowPanel", "LookAt", THOUGHT_KIND, THOUGHT, None),
         ("Airlock", "WindowPanel", "Open", "Gesprochene Zeile", SPEECH, POINT))


def seed():
    story, raw = station_seed()
    from adventure_studio.scumm_player_switch import SWITCH_PLAYER_KIND
    for room, hotspot, _, actor in SWITCHES:
        raw = append_sequence_step(raw, room, hotspot, "Close", SWITCH_PLAYER_KIND, actor, None, None, None)
    return story, raw


def append_line(raw, line):
    room, hotspot, verb, kind, message, point = line
    return append_sequence_step(raw, room, hotspot, verb, kind, None, None, None, None,
                                *(point or (None, None)), "left" if point else None, message,
                                text_right=RIGHT if point else None)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    story, raw = seed()
    raw = append_line(raw, (*LINES[-1][:-1], None))
    source, saved = (output / name for name in ("seed.studio.json", "authored.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    expected = raw
    for line in LINES[:-1]:
        expected = append_line(expected, line)
    room, hotspot, verb, kind, message, point = LINES[-1]
    expected = replace_sequence_step(expected, f"{room}|{hotspot}|{verb}", 0,
                                     kind, None, None, None, None, *point, "left",
                                     message, text_right=RIGHT)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                for room, hotspot, verb, kind, message, point in LINES:
                    select(page, "native-room", room)
                    select(page, "native-hotspot", hotspot)
                    identity = f"{room} / {hotspot} / {verb} [sonst/immer]"
                    if point:
                        select(page, "native-condition-sequence", identity)
                        expect(page.locator("#native-action-subtitle textarea")).to_have_value(message)
                        mode = page.get_by_role("radio", name="Fest, linksbündig")
                        fixed_x = page.locator("#native-speech-x input")
                        fixed_y = page.locator("#native-speech-y input")
                        edge = page.locator("#native-speech-right textarea")
                        if width == 1440:
                            expect(page.get_by_role("radio", name="Bei der Figur")).to_be_checked()
                            expect(fixed_x).to_be_hidden()
                            mode.check()
                            expect(mode).to_be_checked()
                            expect(edge).to_be_visible()
                            fixed_x.fill(str(point[0]))
                            fixed_y.fill(str(point[1]))
                            edge.fill(str(RIGHT))
                            edge.press("Tab")
                            page.locator("#native-action-replace").click()
                        else:
                            expect(mode).to_be_checked()
                            expect(fixed_x).to_have_value(str(point[0]))
                            expect(fixed_y).to_have_value(str(point[1]))
                            expect(edge).to_have_value(str(RIGHT))
                    else:
                        if width == 1440:
                            select(page, "native-action-verb", verb)
                            choose_action(page, kind)
                            select(page, "native-action-actor", "Technikerin" if room == "Service" else "Pilotin")
                            select(page, "native-action-actor", "Spielfigur")
                            page.locator("#native-action-subtitle textarea").fill(message)
                            page.locator("#native-action-add").click()
                        select(page, "native-condition-sequence", identity)
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(message)))
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_value("Spielfigur")
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_raw) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    import os
    import subprocess
    import time
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click, _walk_click
    from adventure_studio.scumm_station_probe import (
        PANELS, PILOT_RGB, ROOM_COLORS, WINDOW_CLICK, _measure, close_rgb, run as station,
    )
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure
    from replay_station_cue_capture import VERBS

    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    _, saved = parse_studio_project((output / "authored.studio.json").read_text())
    for room, hotspot, verb, kind, message, point in LINES:
        fields = sequence_step_fields(saved, f"{room}|{hotspot}|{verb}", 0)
        assert fields[:2] == (kind, None), fields
        assert fields[8] == message, fields
        if point:
            assert fields[5:8] == (*point, "left"), fields
            seq = next(seq for seq in parse_document(saved).interaction_sequences
                       if (seq.room, seq.hotspot_id, seq.verb) == (room, hotspot, verb))
            assert seq.steps[0].placement.clip_right == RIGHT
    game = extract(archive, output / "linked")
    cap_area = (193, 145, 831, 389)

    def witness(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def activate(verb, center):
            _click(*VERBS[verb])
            time.sleep(.16)
            _click(*center)
            subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

        def in_room(image, room):
            return close_rgb(image.getpixel((208, 224)), ROOM_COLORS[room], 8)

        def caption(label, room, verb, center):
            subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
            time.sleep(.35)
            before = frame()
            assert in_room(before, room)
            activate(verb, center)
            captured = []
            end = time.monotonic() + 8
            while time.monotonic() < end:
                image = frame()
                if in_room(image, room):
                    captured.append(image)
                time.sleep(.12)
            assert len(captured) >= 12, label
            settled = captured[-1]
            cleared = settled.crop(cap_area)
            settled.save(folder / f"{label}-cleared.png")
            # A native “look at” can first walk the actor to the object.
            # Compare to the settled image after the caption, not to the
            # old player position. A moving or swinging costume must not
            # satisfy the rectangular, stable text witness.
            last = None
            stable = 0
            found = []
            for image in captured:
                delta = ImageChops.difference(cleared, image.crop(cap_area)).convert("L")
                mask = delta.point(lambda value: 255 if value > 35 else 0)
                box = mask.getbbox()
                n = mask.histogram()[255]
                if not box or not (n >= 100 and 55 < box[2]-box[0] < 355 and
                                   6 <= box[3]-box[1] < (110 if label == "current-player-fixed" else 44)):
                    last, stable = None, 0
                    continue
                signature = box, mask.tobytes()
                stable = stable + 1 if signature == last else 1
                last = signature
                if stable == 4:
                    bounds = [box[0]+cap_area[0], box[1]+cap_area[1], box[2]+cap_area[0], box[3]+cap_area[1]]
                    actor = _measure(image, (192, 224, 832, 472), PILOT_RGB) if room == "airlock" else None
                    rows = [i for i in range(box[1], box[3])
                            if mask.crop((box[0], i, box[2], i + 1)).getbbox()]
                    bands = 1 + sum(b - a >= 4 for a, b in zip(rows, rows[1:]))
                    found.append((image, {"pixels": n, "bounds": bounds, "pilot": actor, "rows": bands}))
            if not found:
                # A fallback evidence strip makes both false negatives and
                # wrongly selected native verb routes reviewable.
                from PIL import Image
                strip = Image.new("RGB", (4 * 320, 3 * 144))
                for i, image in enumerate(captured[::max(1, len(captured)//12)][:12]):
                    view = image.crop((192,184,832,472)).resize((320,144))
                    strip.paste(view, (i%4*320,i//4*144))
                strip.save(folder / f"{label}-samples.png")
                raise AssertionError(f"No stable native text appeared: {label}")
            image, result = found[-1]
            image.save(folder / f"{label}-visible.png")
            return result
        status = PANELS["status"][2]
        initial = caption("current-player-service", "service", "LookAt", status)
        activate("Close", status)

        def pilot_at(condition):
            def check(image):
                pixels, x = _measure(image, (192, 390, 832, 488), PILOT_RGB)
                return (in_room(image, "airlock") and pixels >= 250 and x is not None and condition(x),
                        {"pixels": pixels, "world_x": x})
            return check

        arrived = await_measure(folder, process, "pilot-in-airlock", pilot_at(lambda x: 91 < x < 118))
        _walk_click(536, 450)
        moved = await_measure(folder, process, "pilot-walked", pilot_at(lambda x: x > 144))
        line = caption("current-player-pilot", "airlock", "LookAt", WINDOW_CLICK)
        fixed = caption("current-player-fixed", "airlock", "Open", WINDOW_CLICK)

        pixels, actor_x = line["pilot"]
        assert pixels >= 250 and actor_x is not None, line
        # The thought uses the native default left alignment. ScummVM 2.9
        # clamps the *origin* at x=80 (string.cpp, overhead calculation).
        # The fixed line below explicitly centers instead.
        assert actor_x < 75, line
        assert abs(line["bounds"][0] - (192 + 2 * 80)) <= 6, line
        assert line["bounds"][1] + 15 < initial["bounds"][1], (initial, line)
        assert abs(fixed["bounds"][0] - (192 + 2 * POINT[0])) <= 6, fixed
        assert fixed["bounds"][2] <= 192 + 2 * RIGHT + 6, fixed
        assert fixed["rows"] >= 3, fixed
        activate("Close", WINDOW_CLICK)
        await_measure(folder, process, "back-in-service", lambda image: (in_room(image, "service"), "service"))
        returned = caption("current-player-returned", "service", "LookAt", status)
        assert abs(returned["bounds"][1] - initial["bounds"][1]) <= 4, (initial, returned)
        return {"initial": initial, "pilot": line, "fixed": fixed,
                "returned": returned, "position_before": arrived, "position_after": moved}

    observed = station(game, output / "observation", game / "project.json", service_observer=witness, service_check_only=True)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "current-player-bounds.json").write_text(json.dumps({
        "passed": True, **observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest() for name in
                          ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    (native if "--native" in sys.argv[2:] else browser)(output)
