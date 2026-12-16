"""Author the source and destinations in Studio, then replay unchanged ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, sequence_choices, sequence_steps, set_cue_result_target,
    set_cue_start_input, set_room_cue_result,
)
from gradio_browser_v6_costume_preload import download, open_project, select
from station_cue_call_acceptance import CASES, PANEL, ROOM, TITLE, fixture as call_fixture, identity, linked_hashes
from check_v6_named_native_inspection import extract

TEMP = "Messergebnis"
CONTINUED = "#c44be1"


def fixture():
    story, raw, starts = call_fixture()
    from adventure_studio.scumm_project import parse_document
    cue = next(c.id for c in parse_document(raw).room_cues if c.room == ROOM and c.label == TITLE)
    # Reuse the puzzle, but not its delayed global output. The only capture
    # now stays local until the author chooses how to return the result.
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "replace", 1,
                               kind="Startwert in temporären Ablaufwert übernehmen",
                               target_id=TEMP, source="var:ProbeInput")
    raw = set_cue_start_input(raw, identity("Open"), starts["Open"], "ProbeInput", "number", 7)
    raw = set_cue_start_input(raw, identity("Pull"), starts["Pull"], "ProbeInput", "var:OtherValue", None)
    for verb in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None, 9,
                                   subtitle=CONTINUED)
    return story, raw, starts, cue


def author(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    story, raw, starts, cue = fixture()
    baseline, saved = (output / name for name in ("seed.studio.json", "saved.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))
    captions = {key: title for title, key in sequence_choices(raw)}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source in ((1440, baseline), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 840}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "room-cue-select", TITLE)
                expect(page.get_by_role("combobox", name=f"Ergebnis von {TITLE}", exact=True)).to_be_visible()
                if width == 1440:
                    select(page, "room-cue-result-source", f"Temporär: {TEMP}")
                    page.locator("#room-cue-result-save").click()
                    expect(page.locator("#room-cue-status textarea")).to_have_value("Ergebnis gespeichert.")
                expect(page.locator("#room-cue-result-source [role=combobox]")).to_have_value(f"Temporär: {TEMP}")
                for verb in CASES:
                    select(page, "native-condition-sequence", captions[identity(verb)])
                    caption = sequence_steps(raw, identity(verb))[starts[verb]]
                    select(page, "native-action-step-pick", f"{starts[verb] + 1}. {caption}")
                    target = page.get_by_role("combobox", name=f"Auf {TITLE} warten und Ergebnis speichern in", exact=True)
                    expect(target).to_be_visible()
                    if width == 1440:
                        select(page, "native-cue-result-target", "ProbeResult")
                        page.locator("#native-cue-result-save").click()
                        expect(page.locator("#native-project-report textarea, #native-project-report input")
                               ).to_have_value("Ergebnisziel gespeichert.")
                    expect(target).to_have_value("ProbeResult")
                    rect = target.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                reopened = output / f"{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", reopened)
                if width == 1440:
                    expected = set_room_cue_result(raw, ROOM, cue, "local:" + TEMP)
                    for verb in CASES:
                        expected = set_cue_result_target(expected, identity(verb), starts[verb], "ProbeResult")
                    assert reopened.read_text() == canonical_studio_project(story, expected)
                    saved.write_bytes(reopened.read_bytes())
                else:
                    assert reopened.read_bytes() == saved.read_bytes()
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()
    (output / "studio-proof.json").write_text(json.dumps({
        "playable_sha256": sha256((output / "430.zip").read_bytes()).hexdigest(),
        "project_sha256": sha256(saved.read_bytes()).hexdigest(),
        "linked_sha256": linked_hashes(output / "430.zip"),
    }, indent=2) + "\n")


def native(output):
    import os
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
    from replay_station_cue_capture import ROOF, VERBS

    proof = json.loads((output / "studio-proof.json").read_text())
    archive = output / "430.zip"
    assert sha256(archive.read_bytes()).hexdigest() == proof["playable_sha256"]
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    assert linked_hashes(archive) == proof["linked_sha256"]
    game = extract(archive, output / "game")

    def observe(folder, process):
        def press(name):
            _click(*VERBS[name])
            time.sleep(.15)
            _click(*PANELS["status"][2])

        _click(*PANELS["status"][2])
        time.sleep(4)
        readings = {}
        for verb, (expected, color) in CASES.items():
            press(verb)
            start = time.monotonic()
            while time.monotonic() - start < 7 and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if close_rgb(frame.getpixel(ROOF), bytes.fromhex(CONTINUED[1:]), 10):
                    observed = time.monotonic() - start
                    assert observed >= 1.4, (verb, "continued before the two-second wait", observed)
                    frame.save(folder / (verb + "-continued.png"))
                    break
                time.sleep(.045)
            else:
                raise AssertionError(f"{verb} did not run the action after the awaited result")
            press("LookAt")
            stop = time.monotonic() + 5
            while time.monotonic() < stop and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                rgb = frame.getpixel(ROOF)
                if close_rgb(rgb, bytes.fromhex(color[1:]), 10):
                    frame.save(folder / (verb + ".png"))
                    readings[verb] = {"value": expected, "continued_after_seconds": observed}
                    break
                time.sleep(.06)
            else:
                raise AssertionError(f"{verb} did not expose its awaited result {expected}")
        return readings

    trace = play_station(game, output / "result-calls", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert trace["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-proof.json").write_text(json.dumps({
        **proof, "values": trace["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
