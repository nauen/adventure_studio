"""Author the source and destinations in Studio, then replay unchanged ScummVM."""
from hashlib import sha256
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, sequence_choices, sequence_steps, set_cue_result_target,
    set_cue_start_input, set_room_cue_result, set_sequence_skippable,
)
from gradio_browser_v6_costume_preload import download, open_project, select
from station_cue_call_acceptance import CASES, PANEL, ROOM, TITLE, fixture as call_fixture, identity, linked_hashes
from check_v6_named_native_inspection import extract

TEMP = "Messergebnis"
CONTINUED = "#c44be1"


def fixture():
    story, raw, starts = call_fixture()
    from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, canonical_json, parse_document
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
    doc = parse_document(raw)
    # Instrument the normal authorable worker with a relative game-value
    # write BEFORE its wait. Any repeated write on Escape makes the puzzle
    # reject the result. No native hooks are patched into the exported game.
    routines = tuple(replace(item, steps=(SetGameVariableStep("ProbeCounter", 1, relative=True), *item.steps))
                     if item.id == cue and item.room == ROOM else item for item in doc.room_cues)
    sequences = []
    for item in doc.interaction_sequences:
        if item.room == ROOM and item.hotspot_id == PANEL and item.verb in CASES:
            index = starts[item.verb]
            prefix = (SetGameVariableStep("ProbeCounter", 0),)
            before = (DelayStep(2),) if item.verb == "Open" else ()
            after = (DelayStep(3),) if item.verb == "Close" else ()
            steps = (*prefix, *item.steps[:index], *before, item.steps[index], *after, *item.steps[index + 1:])
            starts[item.verb] += len(prefix) + len(before)
            item = replace(item, steps=steps)
        elif item.room == ROOM and item.hotspot_id == PANEL and item.verb == "LookAt" and item.condition_second_target:
            item = replace(item, condition_second_target="var:ProbeCounter", condition_second_value=1)
        sequences.append(item)
    return story, canonical_json(replace(doc, room_cues=routines, interaction_sequences=tuple(sequences))), starts, cue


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
                    subject = f"{ROOM} / {PANEL} / {verb}"
                    loaded = page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                    target = page.get_by_role("combobox", name=f"Auf {TITLE} warten und Ergebnis speichern in", exact=True)
                    caption = sequence_steps(raw, identity(verb))[starts[verb]]
                    step_label = f"{starts[verb] + 1}. {caption}"

                    def open_start_step():
                        select(page, "native-action-step-pick", step_label)
                        expect(loaded).to_have_value(f"{subject} / Schritt {starts[verb] + 1}")
                        expect(target).to_be_visible()

                    select(page, "native-condition-sequence", captions[identity(verb)])
                    # Both Open and Pull have the same displayed Start step.
                    # The new interaction must publish its own context before
                    # we choose it, and saving Skip intentionally reloads steps.
                    expect(loaded).to_have_value(f"{subject} / Schritt 1")
                    open_start_step()
                    skip_switch = page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)
                    if width == 1440:
                        expect(target).not_to_have_value("ProbeResult")
                        select(page, "native-cue-result-target", "ProbeResult")
                        page.locator("#native-cue-result-save").click()
                        expect(page.locator("#native-project-report textarea, #native-project-report input")
                               ).to_have_value("Ergebnisziel gespeichert.")
                        expect(target).to_have_value("ProbeResult")
                        skip_switch.check()
                        page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
                        expect(page.locator("#native-project-report textarea, #native-project-report input")
                               ).to_have_value("Escape-Überspringen gespeichert")
                        open_start_step()
                    expect(skip_switch).to_be_checked()
                    expect(target).to_have_value("ProbeResult")
                    rect = target.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                reopened = output / f"{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", reopened)
                if width == 1440:
                    expected = set_room_cue_result(raw, ROOM, cue, "local:" + TEMP)
                    for verb in CASES:
                        expected = set_cue_result_target(expected, identity(verb), starts[verb], "ProbeResult")
                        expected = set_sequence_skippable(expected, identity(verb), True)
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
    import subprocess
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
        variants = (("before-call", "Open", .65), ("during-call", "Pull", .65),
                    ("after-call", "Close", 2.85), ("normal", "Close", None))
        for mode, verb, escape_at in variants:
            expected, color = CASES[verb]
            press(verb)
            start = time.monotonic()
            if escape_at is not None:
                time.sleep(escape_at)
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                assert not close_rgb(frame.getpixel(ROOF), bytes.fromhex(CONTINUED[1:]), 10), (mode, "too late")
                subprocess.run(["xdotool", "key", "Escape"], check=True)
            while time.monotonic() - start < 7 and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if close_rgb(frame.getpixel(ROOF), bytes.fromhex(CONTINUED[1:]), 10):
                    observed = time.monotonic() - start
                    if escape_at is None:
                        assert observed >= 4, (verb, "continued before the authored waits", observed)
                    else:
                        assert observed - escape_at < .8, (mode, "did not actually skip", observed)
                    frame.save(folder / (mode + "-continued.png"))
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
                    frame.save(folder / (mode + ".png"))
                    readings[mode] = {"verb": verb, "value": expected, "worker_writes": 1,
                                      "escape_at_seconds": escape_at, "continued_after_seconds": observed}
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
