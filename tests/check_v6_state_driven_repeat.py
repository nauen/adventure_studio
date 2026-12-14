"""Normal authoring of an open loop with both a regular and an explicit end."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND
from adventure_studio.scumm_cue_repeat import CueRepeatAction
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from station_cue_repeat_fixture import COUNT, LABEL, PANEL, ROOM, STOPPED, seed as base_seed

READY, BODY, FOLLOW = "MaintenanceReady", "MaintenanceTail", "MaintenanceFollow"
FINISH, SKIP, FOLLOW_LABEL = "Wiederholung beenden", "Nächster Durchlauf", "Wartungsanzeige aktualisieren"
ARMS = ((f"1 · Dann: {READY} == 1", FINISH), (f"4 · Dann: {COUNT} == 1", SKIP))
PREFIX = "AS_STATE_REPEAT_"


def seed():
    from dataclasses import replace
    from adventure_studio.scumm_project import canonical_json

    story, raw = base_seed()
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        row for row in doc.interaction_sequences if not (
            row.room == ROOM and row.hotspot_id == PANEL and row.verb in ("Open", "Close", "Pull", "LookAt")))))
    cue = next(row for row in doc.room_cues if row.label == LABEL).id
    for index in (3, 2, 1, 0):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "remove", index)
    for kind, details in (
            (BRANCH_CUE_KIND, dict(target_id="var:" + READY, amount=1)),
            ("Spielvariable ändern", dict(target_id="var:" + COUNT, amount=1)),
            ("Warten", dict(amount=3)),
            (BRANCH_CUE_KIND, dict(target_id="var:" + COUNT, amount=1)),
            ("Spielvariable ändern", dict(target_id="var:" + BODY, amount=1))):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, **details)
    raw, following = save_room_cue(raw, ROOM, None, FOLLOW_LABEL)
    raw = edit_room_cue_action(raw, ROOM, following, "steps", "append", kind="Spielvariable ändern",
                               target_id="var:" + FOLLOW, amount=1)

    def action(panel, verb, kind, operand=None, amount=None, label=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, panel, verb, kind, None, None, operand, amount, subtitle=label)

    for target, ready, marker in ((PANEL, 1, "ZERO_START"), ("Relay", 0, "LIVE_START")):
        for name, value in ((COUNT, 0), (STOPPED, 0), (BODY, 0), (FOLLOW, 0), (READY, ready)):
            action(target, "Open", "Spielvariable setzen", "var:" + name, value)
        action(target, "Open", DEBUG_CHECKPOINT_KIND, label=PREFIX + marker)
        action(target, "Open", ROOM_CUE_START, cue)
    action("Relay", "Pull", "Spielvariable setzen", "var:" + READY, 1)
    action("Relay", "Pull", DEBUG_CHECKPOINT_KIND, label=PREFIX + "CHANGED")
    action(PANEL, "Close", ROOM_CUE_STOP, cue)
    for panel, verb, marker, counts in (
            (PANEL, "Pull", "ZERO", (0, 0, 0, 1)),
            (PANEL, "LookAt", "LIVE", (1, 0, 0, 1)),
            ("Relay", "Close", "STOP", (1, 0, 1, 0))):
        action(panel, verb, DEBUG_CHECKPOINT_KIND, label=PREFIX + marker)
        raw = set_sequence_condition(raw, f"{ROOM}|{panel}|{verb}", "var:" + COUNT, counts[0],
                                     second_target="var:" + BODY, second_value=counts[1],
                                     additional_conditions=(("and", "var:" + STOPPED, "==", counts[2]),
                                                            ("and", "var:" + FOLLOW, "==", counts[3])))
    return story, raw, cue, following


def verify(raw):
    cues = parse_document(raw).room_cues
    cue, = (cue for cue in cues if cue.label == LABEL)
    following, = (cue for cue in cues if cue.label == FOLLOW_LABEL)
    assert cue.repeat_until_stopped and cue.repetitions == 1 and cue.handoff_to == following.id
    assert cue.steps[0].when_true == (CueRepeatAction("finish"),)
    assert cue.steps[3].when_true == (CueRepeatAction("next"),)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, _, _ = seed()
    baseline, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, baseline, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            try:
                open_project(page, entry, width == 430)
                select(page, "room-cue-select", LABEL)
                repeat = page.locator("#room-cue-repeat-until-stopped input")
                status = page.locator("#room-cue-status textarea")
                if width == 1440:
                    repeat.check()
                    page.locator("#room-cue-save").click()
                    expect(status).to_have_value("Hintergrundablauf gespeichert.")
                expect(repeat).to_be_checked()
                picker = page.locator("#room-cue-step [role=combobox]")
                for arm, kind in ARMS:
                    # An empty branch can already show a blank picker before
                    # Gradio loads it. Start from a genuinely selected root
                    # step so the reset proves that the requested arm loaded.
                    select(page, "room-cue-branch", "Hauptablauf")
                    picker.click()
                    page.locator("#room-cue-step").get_by_role("option", name=re.compile(r"^1\. ")).click()
                    expect(picker).to_have_value(re.compile(r"^1\. "))
                    select(page, "room-cue-branch", arm)
                    expect(picker).to_have_value("")
                    if width == 1440:
                        select(page, "room-cue-action", kind)
                        page.locator("#room-cue-add").click()
                        expect(status).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    picker.click()
                    page.locator("#room-cue-step").get_by_role("option", name="1. " + kind, exact=True).click()
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(kind)
                if width == 1440:
                    select(page, "room-cue-handoff", FOLLOW_LABEL)
                    page.locator("#room-cue-save").click()
                    expect(status).to_have_value("Hintergrundablauf gespeichert.")
                expect(page.locator("#room-cue-handoff [role=combobox]")).to_have_value(FOLLOW_LABEL)
                download(page, "studio-project-save", "studio-project-download", result)
                _, saved_raw = parse_studio_project(result.read_text())
                verify(saved_raw)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == mobile.read_bytes()


def native(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_station_probe import ITEMS, PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    verify((game / "project.json").read_text())
    linked = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    objects = [chunk for chunk in _descendants(parse_chunks(linked)) if chunk.tag == "OBCD"]
    panels = {}
    for key, marker, center in (("status", "ZERO_START", PANELS["status"][2]),
                                ("relay", "LIVE_START", ITEMS["relay"][2])):
        block, = (chunk for chunk in objects
                  if (PREFIX + marker).encode() in linked[chunk.offset:chunk.end])
        header, = block.find("CDHD")
        panels[key] = (center, int.from_bytes(linked[header.offset + 8:header.offset + 10], "little"))

    def witness(folder, process):
        log = folder / "scummvm.log"
        observed = []
        commands = {"Open": 4, "LookAt": 5, "Close": 7, "Pull": 9}

        def read_since(offset):
            with log.open("rb") as stream:
                stream.seek(offset)
                return stream.read().decode(errors="replace")

        def wait_until(callback, seconds, label):
            deadline = time.monotonic() + seconds
            while process.poll() is None and time.monotonic() < deadline:
                if callback():
                    return True
                time.sleep(.07)
            if label is not None:
                ImageGrab.grab().save(folder / f"missing-{label}.png")
                raise AssertionError(f"Native marker or action missing: {label}")
            return False

        def press(verb, panel="status", expected=None):
            # A selected verb is not yet a completed sentence. Wait for the
            # actual object script before sending any subsequent action.
            for attempt in range(3):
                offset = log.stat().st_size
                if verb == "LookAt" and attempt:
                    _run(["xdotool", "key", "l"], timeout=5)
                else:
                    _click(*VERBS[verb])
                if wait_until(lambda: f"Area=1 cmd={commands[verb]} button=" in read_since(offset), 1.2, None):
                    break
            else:
                raise AssertionError(f"Verb selection not confirmed: {verb}")
            center, ident = panels[panel]
            offset = log.stat().st_size
            _click(*center)
            complete = rf"Script {ident}, offset [^:]+: \[[0-9a-fA-F]+\] o6_stopObjectCode\(\)"
            wait_until(lambda: bool(re.search(complete, read_since(offset))), 16, verb)
            if expected:
                actual = re.findall(rf"DEBUG: ({PREFIX}[A-Z_]+)", read_since(offset))
                assert actual == [PREFIX + expected], (verb, expected, actual)
                observed.append(expected)

        press("Open", expected="ZERO_START")
        press("Pull", expected="ZERO")
        press("Open", "relay", expected="LIVE_START")
        press("Pull", "relay", expected="CHANGED")
        time.sleep(3.4)
        press("LookAt", expected="LIVE")
        press("Open", "relay", expected="LIVE_START")
        press("Close")
        press("Close", "relay", expected="STOP")
        assert observed == ["ZERO_START", "ZERO", "LIVE_START", "CHANGED", "LIVE", "LIVE_START", "STOP"]
        return {"paths": observed}

    result = run(game, output / "observed", game / "project.json", service_observer=witness,
                 service_check_only=True, engine_debug=9)
    ref = run(game, output / "reference", game / "project.json")
    assert result["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "state-driven-repeat.json").write_text(json.dumps({
        **result["service_observation"], "both_endings_passed": True, "reference_checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
