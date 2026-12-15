"""Measure normal speaker colors for a named actor and the active player."""
import json
import re
from hashlib import sha256
from pathlib import Path
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, sequence_steps

ROOM, PANEL, ACTOR = "Service", "StatusPanel", "SpeakerTechnician"
KIND = "Actor Sprechfarbe"
WORDS = "CHECK THE PANEL"
CASES = (
    ("Open", ACTOR, 4, (60, 220, 90)),
    ("LookAt", None, 7, (225, 80, 180)),
)


def seed():
    from tempfile import TemporaryDirectory
    from examples.build_station import EXAMPLE, author_project
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, speaker, _, _ in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, KIND, ACTOR, None, None, 3)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Gesprochene Zeile",
                                   speaker, None, None, None, 110, 60, "left", WORDS)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved = (output / name for name in ("seed.studio.json", "speech-color.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    expected = raw
    for verb, _, color, _ in CASES:
        expected = replace_sequence_step(expected, f"{ROOM}|{PANEL}|{verb}", 0,
                                         KIND, ACTOR, None, None, color)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                for verb, _, color, _ in CASES:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    text = sequence_steps(raw if width == 1440 else expected, f"{ROOM}|{PANEL}|{verb}")[0]
                    select(page, "native-action-step-pick", f"1. {text}")
                    field = page.locator("#native-action-amount input")
                    expect(field).to_have_value("3" if width == 1440 else str(color))
                    if width == 1440:
                        field.fill(str(color))
                        page.locator("#native-action-replace").click()
                        changed = sequence_steps(expected, f"{ROOM}|{PANEL}|{verb}")[0]
                        expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(changed)))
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
                page.context.close()
        app.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    import os
    import subprocess
    from time import monotonic, sleep
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as station
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    game = extract(archive, output / "linked")
    region = (403, 297, 682, 343)

    def verify(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        observed = {}
        for verb, speaker, _, color in CASES:
            subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
            sleep(.4)
            before = frame()
            command = ["xdotool"]
            for x, y in (VERBS[verb], PANELS["status"][2]):
                command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".18"]
            subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)
            baseline = before.crop(region)
            deadline = monotonic() + 8
            while monotonic() < deadline:
                image = frame()
                crop = image.crop(region)
                delta = ImageChops.difference(baseline, crop).convert("L")
                colored = [rgb for rgb, amount in zip(crop.getdata(), delta.getdata())
                           if amount > 22 and close_rgb(rgb, color, 12)]
                if len(colored) > 80:
                    image.save(folder / f"{verb}-color.png")
                    observed[verb] = {"speaker": speaker or "current", "rgb": list(color), "pixels": len(colored)}
                    break
                sleep(.06)
            else:
                image.save(folder / f"{verb}-missing-color.png")
                raise AssertionError(f"{verb} did not show speaker color {color}")
            deadline = monotonic() + 8
            while monotonic() < deadline:
                if ImageChops.difference(frame().crop(region), baseline).getbbox() is None:
                    break
                sleep(.08)
            else:
                raise AssertionError(f"{verb} caption did not clear")
        return observed

    watch = station(game, output / "speaker-color", game / "project.json", service_check_only=True, service_observer=verify)
    assert watch["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "speaker-color.json").write_text(json.dumps({
        "passed": True, **watch["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    (native if "--native" in sys.argv else browser)(Path(sys.argv[1]))
