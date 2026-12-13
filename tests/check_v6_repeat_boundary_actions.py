"""Normal Station authoring and native checks for two loop exits."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_cue_cases import CASES_CUE_KIND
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

TAIL, FOLLOW, MODE = "WarningBody", "WarningFollowup", "WarningMode"
NEXT, FINISH = "Nächster Durchlauf", "Wiederholung beenden"
ARMS = ((f"3 · Bei 2: {COUNT}", NEXT),
        (f"3 · Bei 3: {COUNT} / 1 · Dann: {MODE} == 0", FINISH),
        (f"3 · Bei 4: {COUNT}", NEXT))


def seed():
    from dataclasses import replace
    from adventure_studio.scumm_project import canonical_json

    story, raw = base_seed()
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        row for row in doc.interaction_sequences
        if not (row.room == ROOM and row.hotspot_id == PANEL and row.verb in ("Open", "Close", "Pull", "LookAt")))))
    cue = next(row for row in doc.room_cues if row.label == LABEL).id
    raw, following = save_room_cue(raw, ROOM, None, "Wartungsanzeige aktualisieren")
    raw = edit_room_cue_action(raw, ROOM, following, "steps", "append", kind="Spielvariable ändern",
                               target_id="var:" + FOLLOW, amount=1)
    raw, _ = save_room_cue(raw, ROOM, cue, LABEL, repetitions=4, handoff_to=following)
    # Reuse first step's counter; replace the test's remaining palette steps.
    for index in (3, 2, 1):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "remove", index)

    def edit(kind, **fields):
        nonlocal raw
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, **fields)
    edit("Warten", amount=2)
    edit(CASES_CUE_KIND, target_id="var:" + COUNT, subtitle="2, 3, 4")
    edit(BRANCH_CUE_KIND, branch_path=((2, "case=3"),),
         target_id="var:" + MODE, amount=0)
    edit("Spielvariable ändern", target_id="var:" + TAIL, amount=1)

    def action(verb, kind, operand=None, amount=None, label=None, *, target=PANEL):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, target, verb, kind, None, None, operand, amount, subtitle=label)

    # Keep the original StatusPanel Push (alarm disarm) intact and avoid
    # inheriting its existing Alarm == 1 guard in the quiet test start.
    for target, mode in ((PANEL, 0), ("Relay", 1)):
        for name, value in ((COUNT, 0), (STOPPED, 0), (FOLLOW, 0), (TAIL, 0), (MODE, mode)):
            action("Open", "Spielvariable setzen", "var:" + name, value, target=target)
        action("Open", DEBUG_CHECKPOINT_KIND, label="AS_BOUNDARY_START", target=target)
        action("Open", ROOM_CUE_START, cue, target=target)
    action("Close", ROOM_CUE_STOP, cue)
    action("Pull", DEBUG_CHECKPOINT_KIND, label="AS_BOUNDARY_EARLY")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Pull", "var:" + COUNT, 3,
                                 second_target="var:" + TAIL, second_value=1,
                                 additional_conditions=(("and", "var:" + FOLLOW, "==", 1),
                                                        ("and", "var:" + STOPPED, "==", 0)))
    action("LookAt", DEBUG_CHECKPOINT_KIND, label="AS_BOUNDARY_LAST")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + COUNT, 4,
                                 second_target="var:" + TAIL, second_value=2,
                                 additional_conditions=(("and", "var:" + FOLLOW, "==", 1),
                                                        ("and", "var:" + STOPPED, "==", 0)))
    raw = append_sequence_step(raw, ROOM, "Relay", "Close", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_BOUNDARY_CANCEL")
    raw = set_sequence_condition(raw, f"{ROOM}|Relay|Close", "var:" + COUNT, 3, operator="<",
                                 second_target="var:" + FOLLOW, second_value=0,
                                 additional_conditions=(("and", "var:" + STOPPED, "==", 1),))
    return story, raw, cue


def author_from_form(raw, cue):
    for path, kind in ((((2, "case=2"),), NEXT),
                       (((2, "case=3"), (0, "when_true")), FINISH),
                       (((2, "case=4"),), NEXT)):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=kind, branch_path=path)
    return raw


def verify(raw):
    [cue] = [row for row in parse_document(raw).room_cues if row.label == LABEL]
    assert cue.repetitions == 4 and cue.handoff_to is not None
    cases = cue.steps[2].cases
    assert [case.value for case in cases] == [2, 3, 4]
    assert cases[0].steps == cases[2].steps == (CueRepeatAction("next"),)
    assert cases[1].steps[0].when_true == (CueRepeatAction("finish"),)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = seed()
    baseline, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, baseline, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "room-cue-select", LABEL)
                picker = page.locator("#room-cue-step [role=combobox]")
                for arm, kind in ARMS:
                    select(page, "room-cue-branch", arm)
                    # The branch label updates on input; only the reset of
                    # the old step confirms that the editor loaded this arm.
                    expect(picker).to_have_value("")
                    if width == 1440:
                        select(page, "room-cue-action", kind)
                        page.locator("#room-cue-add").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Aktionen gespeichert: 1 Schritt.")
                    picker.click()
                    page.locator("#room-cue-step").get_by_role("option", name="1. " + kind, exact=True).click()
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(kind)
                download(page, "studio-project-save", "studio-project-download", result)
                saved_story, saved_raw = parse_studio_project(result.read_text())
                assert saved_story == story
                verify(saved_raw)
                assert saved_raw == author_from_form(raw, cue)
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
    for key, marker, center in (("status", "EARLY", PANELS["status"][2]),
                                ("relay", "CANCEL", ITEMS["relay"][2])):
        block, = (chunk for chunk in objects
                  if ("AS_BOUNDARY_" + marker).encode() in linked[chunk.offset:chunk.end])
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
                actual = re.findall(r"DEBUG: (AS_BOUNDARY_[A-Z]+)", read_since(offset))
                assert actual == ["AS_BOUNDARY_" + expected], (verb, expected, actual)
                observed.append(expected)

        press("Open", expected="START")
        time.sleep(6.6)
        press("Pull", expected="EARLY")
        press("Open", "relay", expected="START")
        time.sleep(8.7)
        press("LookAt", expected="LAST")
        press("Open", expected="START")
        press("Close")
        time.sleep(7.0)
        press("Close", "relay", expected="CANCEL")
        assert observed == ["START", "EARLY", "START", "LAST", "START", "CANCEL"]
        return {"paths": observed}

    result = run(game, output / "observed", game / "project.json", service_observer=witness,
                 service_check_only=True, engine_debug=9)
    ref = run(game, output / "reference", game / "project.json")
    assert result["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "repeat-boundary-actions.json").write_text(json.dumps({
        **result["service_observation"], "both_endings_passed": True, "reference_checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
