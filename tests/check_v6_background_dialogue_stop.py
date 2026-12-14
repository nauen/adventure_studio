"""Normal Studio authoring and early native dismissal of the active message."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_frame_wait import DIALOGUE_STOP_KIND, StopActiveMessage, WaitScriptUpdates
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from examples.build_station import EXAMPLE, author_project

ROOM, NAME = "Service", "Durchsage abbrechen"
TEXT = "DIE LEITUNG WIRD GEPRUEFT. DIE LEITUNG BLEIBT BIS ZUR FREIGABE GESCHLOSSEN."
MARKER = "#fa3060"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, NAME)
    # Start the independent cue first, while Close then shows the message.
    # Pull displays the identical text without arming dismissal.
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielbilder warten", amount=56)
    for verb in ("Open", "Close"):
        raw = append_sequence_step(raw, ROOM, "StatusPanel", verb, ROOM_CUE_START, None, None, cue, None)
    for verb in ("Close", "Pull"):
        raw = append_sequence_step(raw, ROOM, "StatusPanel", verb, ROOM_NOTICE_KIND,
                                   None, None, None, None, 60, 28, subtitle=TEXT)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved, mobile = (output / name for name in ("source.studio.json", "saved.studio.json", "mobile.studio.json"))
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        engine = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "room-cue-select", NAME)
                status = page.locator("#room-cue-status textarea, #room-cue-status input")
                amount = page.locator("#room-cue-value input")
                if width == 1440:
                    select(page, "room-cue-action", DIALOGUE_STOP_KIND)
                    expect(amount).to_be_hidden()
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 2 Schritte.")
                    select(page, "room-cue-action", "Raumfarbe setzen")
                    expect(amount).to_have_accessible_name("Palettenplatz")
                    amount.fill("12")
                    amount.press("Tab")
                    color = page.locator("#room-cue-color textarea, #room-cue-color input")
                    color.fill(MARKER)
                    color.press("Tab")
                    page.locator("#room-cue-add").click()
                    expect(status).to_have_value("Aktionen gespeichert: 3 Schritte.")
                select(page, "room-cue-step", f"2. {DIALOGUE_STOP_KIND}")
                expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(DIALOGUE_STOP_KIND)
                expect(amount).to_be_hidden()
                authored = saved if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", authored)
                author_story, restored = parse_studio_project(authored.read_text())
                assert author_story == story
                cue, = parse_document(restored).room_cues
                delay, stop, paint = cue.steps
                assert delay == WaitScriptUpdates(56) and stop == StopActiveMessage()
                assert (paint.index, paint.red, paint.green, paint.blue) == (12, 250, 48, 96)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


def message_ink(baseline, current):
    glyph_color = (65, 129, 189)
    return sum(old != glyph_color and new == glyph_color
               for old, new in zip(baseline.getdata(), current.getdata(), strict=True))


def native(browser_output, output):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, _walk_click, close_rgb, in_room, observation, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    output.mkdir(parents=True, exist_ok=True)
    archive = browser_output / "430.zip"
    assert archive.read_bytes() == (browser_output / "1440.zip").read_bytes()
    game = extract(archive, output / "game")

    def observe(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def act(verb, panel="status"):
            subprocess.run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
                            "sleep", ".23", "mousemove", *map(str, PANELS[panel][2]), "sleep", ".15",
                            "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

        def until(label, condition, timeout=14):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                image = frame()
                if result := condition(image):
                    image.save(folder / f"scummvm-{label}.png")
                    return result
                time.sleep(.075)
            frame().save(folder / f"scummvm-{label}-missing.png")
            raise AssertionError(f"Native dialogue stop did not reach {label}")

        baseline = frame().crop((295, 230, 806, 280))
        def ink(image):
            # Palette marker can recolor this crop too; count only new caption glyphs.
            live = image.crop((295, 230, 806, 280))
            return message_ink(baseline, live)

        def marker(image):
            colors = image.crop((204, 300, 820, 490)).getcolors(640 * 400)
            return sum(count for count, rgb in colors if close_rgb(rgb, (250, 48, 96), 8))

        def active(image):
            return ink(image) if ink(image) > 85 and marker(image) == 0 else None

        def reset():
            for room, coords in (("control", (240, 400)), ("service", (768, 400))):
                _walk_click(*coords)
                def room_check(image):
                    label = "reset-" + room
                    image.save(folder / f"scummvm-{label}.png")
                    return in_room(observation(folder, label), room)
                until("reset-" + room, room_check)
            assert marker(frame()) == 0

        assert not marker(frame())
        act("Pull")
        control_ink = until("same-message-without-stop", active)
        control_start = time.monotonic()
        until("message-ends-naturally", lambda im: ink(im) < 30 and marker(im) == 0)
        control_elapsed = time.monotonic() - control_start

        act("Close")
        dismissed_ink = until("active-message-before-dismissal", active)
        stop_start = time.monotonic()
        stopped = until("dismissed-and-cue-continues",
                        lambda im: marker(im) if ink(im) < 30 and marker(im) > 500 else None)
        stop_elapsed = time.monotonic() - stop_start
        assert control_elapsed > stop_elapsed + .25, (control_elapsed, stop_elapsed)
        reset()

        act("Open")
        idle = until("idle-stop-still-continues",
                     lambda im: marker(im) if ink(im) < 30 and marker(im) > 500 else None)
        return {"control_ink_pixels": control_ink, "dismissed_ink_pixels": dismissed_ink,
                "after_stop_marker_pixels": stopped, "idle_stop_marker_pixels": idle,
                "natural_seconds": control_elapsed, "dismissed_seconds": stop_elapsed}

    result = run(game, output / "message", game / "project.json", service_observer=observe, service_check_only=True)
    assert result["service_check_passed"]
    reference = run(game, output / "both-endings", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "dialogue-stop.json").write_text(json.dumps({
        **result["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "browser":
        browser(Path(sys.argv[2]))
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
