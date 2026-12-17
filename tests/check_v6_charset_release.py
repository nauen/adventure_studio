"""Compare active font pixels and actual alternate font eviction and reload."""
import json
import os
import subprocess
import time
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_charset_switch import TEXT_CHARSET_LABELS, TEXT_CHARSET_RELEASE_KIND
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, sequence_steps
from examples.build_station import EXAMPLE, author_project
from PIL import ImageChops, ImageGrab
from adventure_studio.scumm_station_probe import PANELS
from replay_station_cue_capture import VERBS as REFERENCE_VERBS

ROOM, PANEL = "Service", "StatusPanel"
VERBS = {**REFERENCE_VERBS, "Push": (410, 534)}
LABELS = TEXT_CHARSET_LABELS
MODES = (("Open", "alternate"), ("Pull", "standard"), ("LookAt", "alternate"), ("Close", "standard"), ("Push", "alternate"))


def projects():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, _ in MODES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_NOTICE_KIND,
                                   None, None, None, None, 110, 60, subtitle=MESSAGE)
    expected = raw
    for verb, label in MODES:
        expected = replace_sequence_step(expected, f"{ROOM}|{PANEL}|{verb}", 0,
                                         LABELS[label], None, None, None, None)
    expected = append_sequence_step(expected, ROOM, PANEL, "Close", TEXT_CHARSET_RELEASE_KIND,
                                    None, None, None, None)
    return story, raw, expected


def browser(output, upload=None):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    story, raw, expected = projects()
    output.mkdir(parents=True, exist_ok=True)
    seed, saved = (output / name for name in ("seed.studio.json", "charset-release.studio.json"))
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, seed), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                if width == 1440 and upload is not None:
                    page.get_by_text("Eigene SCUMM-Schrift prüfen (.char)", exact=True).click()
                    page.locator("#native-char-source input[type=file]").set_input_files(str(upload))
                    page.locator("#native-char-alternate-apply").click()
                    expect(page.locator("#native-char-alternate textarea")).to_have_value(
                        re.compile(sha256(upload.read_bytes()).hexdigest()[:12]))
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", PANEL)
                for verb, mode in MODES:
                    identity = f"{ROOM}|{PANEL}|{verb}"
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    if width == 1440:
                        select(page, "native-action-step-pick", f"1. {sequence_steps(raw, identity)[0]}")
                        choose_action(page, LABELS[mode])
                        page.locator("#native-action-replace").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(re.escape(LABELS[mode])))
                if width == 1440:
                    select(page, "native-action-verb", "Close")
                    choose_action(page, TEXT_CHARSET_RELEASE_KIND)
                    page.locator("#native-action-add").click()
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(f"{ROOM} / {PANEL} / Close")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(re.escape(TEXT_CHARSET_RELEASE_KIND)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    reopened_story, reopened_raw = parse_studio_project(saved.read_text())
                    actual = parse_document(reopened_raw)
                    if upload is not None:
                        from dataclasses import replace
                        assert actual.alternate_charset.char_bytes == upload.read_bytes()
                        actual = replace(actual, alternate_charset=None)
                    assert reopened_story == story and actual == parse_document(expected)
                if width == 430:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(f"{ROOM} / {PANEL} / Close")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(re.escape(TEXT_CHARSET_RELEASE_KIND)))
                    mobile = output / "charset-release-mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert saved.read_bytes() == mobile.read_bytes()
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


MESSAGE = "STATION CONTROL"
AREA = (399, 293, 700, 356)


def witness(output, proc):
    def crop():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(AREA)

    resource_log = output / "scummvm.log"
    resource = re.compile(r"\b(loadResource|nukeResource)\(charset,\s*(\d+)\)", re.IGNORECASE)
    def loaded():
        return resource.findall(resource_log.read_text(encoding="utf-8", errors="replace"))

    observed, masks = {}, {}
    at_entry = loaded()
    frames = {}
    for verb, _ in MODES:
        before_resources = loaded()
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(.35)
        baseline = crop()
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".19"]
        subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            candidate = crop()
            mask = ImageChops.difference(baseline, candidate).convert("L").point(lambda x: 255 if x >= 35 else 0)
            pixels = mask.histogram()[255]
            if pixels > 140:
                candidate.save(output / f"{verb}-charset.png")
                observed[verb] = {"ink": pixels, "bounds": mask.getbbox()}
                masks[verb] = mask.tobytes()
                break
            time.sleep(.06)
        else:
            candidate.save(output / f"{verb}-missing.png")
            raise AssertionError(f"{verb} did not display a measurable charset")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if ImageChops.difference(baseline, crop()).getbbox() is None:
                break
            time.sleep(.06)
        else:
            raise AssertionError(f"{verb} did not clear to the same background")
        # The release step follows a completed notice, not its first frame.
        if verb == "Close":
            until = time.monotonic() + 5
            while time.monotonic() < until:
                if any(command == "nukeResource" for command, _ in loaded()[len(before_resources):]):
                    break
                time.sleep(.05)
        frames[verb] = loaded()[len(before_resources):]
    print("Font loads and releases:", at_entry, frames, observed, flush=True)
    assert masks["Open"] == masks["LookAt"] == masks["Push"], observed
    assert masks["Pull"] == masks["Close"] and masks["Pull"] != masks["Open"], observed
    (command, alternate), = frames["Open"]
    assert command == "loadResource" and ("loadResource", alternate) not in at_entry, (at_entry, frames)
    assert not frames["Pull"] and not frames["LookAt"], frames
    assert frames["Close"] == [("nukeResource", alternate)], frames
    assert frames["Push"] == [("loadResource", alternate)], frames
    return {"pixels": observed, "released_and_reloaded_resource": alternate, "resources": frames}



def native(output):
    from adventure_studio.scumm_station_probe import run as station
    from check_v6_named_native_inspection import extract

    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    assert (output / "charset-release.studio.json").read_bytes() == (output / "charset-release-mobile.studio.json").read_bytes()
    game = extract(archive, output / "linked")
    observed = station(game, output / "observations", game / "project.json",
                       service_check_only=True, service_observer=witness)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "charset-release.json").write_text(json.dumps({
        "passed": True, "measurements": observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    if "--native" in sys.argv:
        native(output)
    else:
        browser(output, Path(sys.argv[3]) if "--upload" in sys.argv else None)
