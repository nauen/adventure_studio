"""Author the source and destinations in Studio, then replay unchanged ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from tempfile import TemporaryDirectory
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_room_cue_result, set_sequence_condition,
)
from adventure_studio.studio_nested_cue_inputs import (
    nested_cue_input_selection, save_nested_cue_input, save_nested_cue_result,
)
from gradio_browser_v6_costume_preload import download, open_project, select
from station_cue_call_acceptance import PANEL, ROOM, linked_hashes, identity
from check_v6_named_native_inspection import extract
from examples.build_station import EXAMPLE, author_project

TITLE = "Messwert nach Wartezeit"
TEMP = "Messergebnis"
CALLS = (("Erste Messung", "ProbeFirst", 7), ("Zweite Messung", "ProbeSecond", 24),
         ("Abbrechbare Messung", "ProbeCanceled", 41))


def step_index(name):
    return int(name == CALLS[2][0])


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, worker = save_room_cue(raw, ROOM, None, TITLE)
    raw = edit_room_cue_action(raw, ROOM, worker, "steps", "append",
                               kind="Startwert in temporären Ablaufwert übernehmen",
                               target_id=TEMP, source="var:ProbeInput")
    raw = edit_room_cue_action(raw, ROOM, worker, "steps", "append", kind="Warten", amount=4)
    def append(project, verb, kind, target=None, amount=None, color=None):
        return append_sequence_step(project, ROOM, PANEL, verb, kind, None, None, target, amount, subtitle=color)

    owners = {}
    for name, result, input_value in CALLS:
        raw, owner = save_room_cue(raw, ROOM, None, name)
        owners[name] = owner
        if step_index(name):
            raw = edit_room_cue_action(raw, ROOM, owner, "steps", "append", kind="Spielvariable setzen",
                                       target_id="var:" + result, amount=90)
        raw = edit_room_cue_action(raw, ROOM, owner, "steps", "append", kind=ROOM_CUE_START, target_id=worker)
        location = ROOM, owner, (), step_index(name)
        ticket = nested_cue_input_selection(raw, *location)[-1]
        raw = save_nested_cue_input(raw, *location, ticket, "ProbeInput", "number", input_value)
        raw = append(raw, "Open", "Spielvariable setzen", "var:" + result, 0)
    for name, _, _ in CALLS[:2]:
        raw = append(raw, "Open", ROOM_CUE_START, owners[name])
    raw = append(raw, "Pull", ROOM_CUE_START, owners[CALLS[2][0]])
    raw = append(raw, "Close", ROOM_CUE_STOP, owners[CALLS[2][0]])
    raw = append(raw, "Close", "Spielvariable setzen", "var:ProbeFirst", 0)
    raw = append(raw, "LookAt", "Raumfarbe setzen", amount=9, color="#8ab243")
    raw = set_sequence_condition(raw, identity("LookAt"), "var:ProbeFirst", 7,
                                 second_target="var:ProbeSecond", second_value=24)
    raw = append(raw, "LookAt", "Raumfarbe setzen", amount=9, color="#388bbd")
    raw = set_sequence_condition(raw, identity("LookAt"), "var:ProbeFirst", 0,
                                 second_target="var:ProbeCanceled", second_value=90)
    return story, raw, worker, owners


def author(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue, owners = fixture()
    baseline, saved = (output / name for name in ("seed.studio.json", "saved.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))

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
                for name, result, _ in CALLS:
                    select(page, "room-cue-select", name)
                    # The cue picker itself updates immediately; the backend
                    # then replaces its heading and clears the old step index
                    # in one update. Do not select from the previous cue's
                    # still-visible list (the first two share the same label).
                    expect(page.get_by_role("combobox", name=f"Ergebnis von {name}", exact=True)).to_be_visible()
                    expect(page.locator("#room-cue-step [role=combobox]")).to_have_value("")
                    expect(page.locator("#room-cue-call-result-target [role=combobox]")).not_to_be_visible()
                    number = step_index(name) + 1
                    caption = (f"{number}. Hintergrundablauf starten: {TITLE}" if width == 1440
                               else f"{number}. Auf {TITLE} warten · Ergebnis in {result}")
                    select(page, "room-cue-step", caption)
                    target = page.get_by_role("combobox", name="Warten und Ergebnis speichern in", exact=True)
                    expect(target).to_be_visible()
                    if width == 1440:
                        expect(target).to_have_value("Unabhängig starten (nicht warten)")
                        select(page, "room-cue-call-result-target", f"Spielwert: {result}")
                        page.locator("#room-cue-call-result-save").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Aufruf mit Ergebnis gespeichert.")
                    expect(target).to_have_value(f"Spielwert: {result}")
                    rect = target.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                reopened = output / f"{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", reopened)
                if width == 1440:
                    expected = set_room_cue_result(raw, ROOM, cue, "local:" + TEMP)
                    for name, result, _ in CALLS:
                        location = ROOM, owners[name], (), step_index(name)
                        ticket = nested_cue_input_selection(expected, *location)[-1]
                        expected = save_nested_cue_result(expected, *location, ticket, f"var:{result}")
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
        def see(marker, color):
            press("LookAt")
            stop = time.monotonic() + 5
            while time.monotonic() < stop and process.poll() is None:
                frame = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                if close_rgb(frame.getpixel(ROOF), bytes.fromhex(color[1:]), 10):
                    frame.save(folder / (marker + ".png"))
                    return
                time.sleep(.06)
            raise AssertionError(f"Missing Station 7 marker: {marker}")

        press("Open")
        time.sleep(5.2)
        see("parallel-7-and-24", "#8ab243")
        readings["parallel"] = [7, 24]
        press("Pull")
        time.sleep(.5)
        press("Close")
        time.sleep(5.2)
        see("canceled-stays-90", "#388bbd")
        readings["canceled"] = 90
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
