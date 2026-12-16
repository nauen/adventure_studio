"""Author and replay a real unmatched guarded alternative in Station 7."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import re
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, edit_room_cue_action, replace_sequence_step,
    save_custom_verb, save_room_cue, sequence_choices, set_sequence_condition,
)
from check_v6_gamewide_action_feedback import LABEL, NAME, ROOM, seed as general_fixture

OPEN, CUSTOM, VERB_LABEL = "Hinweis beim Öffnen", "Hinweis beim Untersuchen", "Untersuchen"
# The pinned Road bootstrap links Openable as class 2 (verified below
# against the emitted original default handler rather than hard-coding
# assumptions about declaration order in the upstream linker).
OPENABLE_CLASS = 2
CASES = ((NAME, "Alle unbelegten Verben", None), (OPEN, "Öffnen", "Open"),
         (CUSTOM, VERB_LABEL, "ASCustomVerb0"))


def seed():
    story, raw = general_fixture()
    # Use the free bottom row so the added verb does not overlap Pick up.
    raw, custom = save_custom_verb(raw, None, VERB_LABEL, 10, 192, key=ord("x"))
    assert custom == "ASCustomVerb0"
    for label, variable in ((OPEN, "AntwortOeffnen"), (CUSTOM, "AntwortPruefen")):
        raw, cue = save_room_cue(raw, ROOM, None, label, scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable ändern",
                                   target_id="var:" + variable, amount=1)
    # Add normal, unrelated observer actions; none of the tested
    # fallback sentences gets an authored object-verb entry.
    raw = append_sequence_step(raw, ROOM, "AlarmPanel", "LookAt", "Objektklasse setzen",
                               None, None, "AlarmPanel", OPENABLE_CLASS)
    raw = append_sequence_step(raw, ROOM, "AlarmPanel", "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_VFB_READY")
    key = f"{ROOM}|StatusPanel|Close"
    general, opened, examined = "var:AllgemeineReaktionen", "var:AntwortOeffnen", "var:AntwortPruefen"
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_VFB_BASE")
    raw = set_sequence_condition(raw, key, general, 0,
                                 second_target=opened, second_value=0,
                                 additional_conditions=(("and", examined, "==", 0), ("and", "AlarmPanel", "==", 1)))
    base, = (value for _, value in sequence_choices(raw) if value.startswith(key + "|"))
    # The fixture's visible AlarmPanel starts in state 1. Its stock
    # Close and Open paths must change that state without using a cue.
    for mark, g, o, c, state in (("OPEN", 0, 1, 0, 1), ("CUSTOM", 0, 1, 1, 1),
                                   ("GENERAL", 1, 1, 1, 1), ("DOORCLOSED", 1, 1, 1, 0)):
        prior = {value for _, value in sequence_choices(raw)}
        raw = duplicate_sequence_variant(raw, base, general, g,
                                         second_target=opened, second_value=o,
                                         additional_conditions=(("and", examined, "==", c),
                                                                ("and", "AlarmPanel", "==", state)))
        new, = (value for _, value in sequence_choices(raw) if value not in prior)
        raw = replace_sequence_step(raw, new, 0, DEBUG_CHECKPOINT_KIND,
                                    None, None, None, None, subtitle="AS_VFB_" + mark)
    guarded = f"{ROOM}|StatusPanel|Open"
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_VFB_MATCH")
    raw = set_sequence_condition(raw, guarded, "var:AntwortOeffnen", 1)
    return story, raw


def guarded_choice(raw):
    return next((label, key) for label, key in sequence_choices(raw)
                if key.startswith(f"{ROOM}|StatusPanel|Open|"))


def verify(raw):
    document = parse_document(raw)
    guarded, = (seq for seq in document.interaction_sequences
                if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, "StatusPanel", "Open"))
    assert guarded.fallback_when_unmatched and guarded.condition_variable == "AntwortOeffnen"
    cues = {cue.label: cue for cue in document.room_cues}
    for label, _, verb in CASES:
        assert cues[label].start_on_unhandled_action
        assert cues[label].unhandled_action_verb == verb


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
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
                for name, verb_label, _ in CASES:
                    select(page, "room-cue-select", name)
                    expect(page.get_by_role("textbox", name="Name des Hintergrundablaufs")).to_have_value(name)
                    trigger = page.locator("#room-cue-trigger").get_by_role("radio", name=LABEL, exact=True)
                    feedback = page.locator("#room-cue-feedback-verb [role=combobox]")
                    if width == 1440:
                        expect(page.locator("#room-cue-trigger").get_by_role("radio", name="Durch eine Interaktion")).to_be_checked()
                        expect(feedback).to_be_hidden()
                        page.locator("#room-cue-trigger label").filter(has_text=LABEL).click()
                        expect(feedback).to_be_visible()
                        select(page, "room-cue-feedback-verb", verb_label)
                        page.locator("#room-cue-save").click()
                        # A project download is also a persisted per-cue check,
                        # not just the dropdown's immediate local value.
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Hintergrundablauf gespeichert.")
                        checkpoint = saved if name == CUSTOM else output / (name.replace(" ", "-") + ".studio.json")
                        download(page, "studio-project-save", "studio-project-download", checkpoint)
                        _, partial = parse_studio_project(checkpoint.read_text())
                        current = next(c for c in parse_document(partial).room_cues if c.label == name)
                        assert current.start_on_unhandled_action and current.unhandled_action_verb == next(
                            fallback for title, _, fallback in CASES if name == title)
                    expect(trigger).to_be_checked()
                    expect(feedback).to_have_value(verb_label)
                    rect = feedback.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                label, _ = guarded_choice(raw)
                page.locator("#native-condition-sequence").scroll_into_view_if_needed()
                select(page, "native-condition-sequence", label)
                # A different guarded action may already have a visible checkbox
                # while this request is in flight. Its target-specific label is
                # published with the value and save token in the same response.
                toggle = page.get_by_role(
                    "checkbox", name="Normale Ersatzreaktion für Öffnen: StatusPanel (Service)", exact=True)
                expect(toggle).to_be_visible()
                rect = toggle.bounding_box()
                assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                if width == 1440:
                    expect(toggle).not_to_be_checked()
                    toggle.check()
                    page.locator("#native-unmatched-fallback-save").click()
                    expect(page.locator("#native-project-report textarea, #native-project-report input")
                           ).to_have_value("Interaktionsablauf geändert und validiert")
                expect(toggle).to_be_checked()
                download(page, "studio-project-save", "studio-project-download", result)
                saved_story, saved_raw = parse_studio_project(result.read_text())
                assert saved_story == story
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
    archive = (output / "430.zip").read_bytes()
    assert (output / "1440.zip").read_bytes() == archive
    (output / "fallback-by-verb-browser.json").write_text(json.dumps({
        "archive_sha256": sha256(archive).hexdigest(),
        "project_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_binary import _descendants, parse_chunks
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_export_inspection import inspect_export
    from adventure_studio.scumm_station_probe import ITEMS, PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    archive = output / "430.zip"
    payload = archive.read_bytes()
    report = json.loads((output / "fallback-by-verb-browser.json").read_text())
    assert payload == (output / "1440.zip").read_bytes()
    assert report["archive_sha256"] == sha256(payload).hexdigest()
    assert report["project_sha256"] == sha256((output / "saved.studio.json").read_bytes()).hexdigest()
    game = extract(archive, output / "linked")
    verify((game / "project.json").read_text())
    # Identify the actual loaded default script from the compiled resource
    # index, not from assumptions about its slot number on another build.
    script, = (r for r in inspect_export(archive) if r.tag == "SCRP"
               and b"It's not the kind of thing that can be opened." in r.data)
    fallback = script.number
    # In the stock negative Openable guard, local word 1 is objA.
    # The compiler emits class word, then class count 1, then ifClassOfIs.
    assert b"\x03\x01\x40\x01" + OPENABLE_CLASS.to_bytes(2, "little") + b"\x00\x01\x6d" in script.data
    # Read the linked action IDs from the two specific guard expressions.
    # Their test is load vrb, push verb, equals, branch-if-not.
    guards = [int.from_bytes(word, "little")
              for word in re.findall(rb"\x03\x00\x40\x01(..)\x0e\x5d", script.data, re.DOTALL)]
    assert len(guards) == 2 and guards[0] == 4 and guards[1] > 12, guards
    custom_id = guards[1]
    linked = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    objects = [chunk for chunk in _descendants(parse_chunks(linked)) if chunk.tag == "OBCD"]
    panels = {}
    for key, marker, center in (("status", b"AS_VFB_BASE", PANELS["status"][2]),
                                ("alarm", b"AS_VFB_READY", PANELS["alarm"][2]),
                                ("relay", b"LOKALE REAKTION", ITEMS["relay"][2])):
        block, = (chunk for chunk in objects if marker in linked[chunk.offset:chunk.end])
        header, = block.find("CDHD")
        panels[key] = (center, int.from_bytes(linked[header.offset + 8:header.offset + 10], "little"))

    def witness(folder, process):
        log = folder / "scummvm.log"
        observed = []
        commands = {"Open": 4, "LookAt": 5, "Close": 7, "Pull": 9, "Custom": custom_id}

        def read_since(offset):
            with log.open("rb") as stream:
                stream.seek(offset)
                return stream.read().decode(errors="replace")

        def wait_until(callback, seconds, label=None):
            deadline = time.monotonic() + seconds
            while process.poll() is None and time.monotonic() < deadline:
                if callback():
                    return True
                time.sleep(.07)
            if label is not None:
                ImageGrab.grab().save(folder / f"missing-{label}.png")
                raise AssertionError(f"Native marker or action missing: {label}")
            return False

        def press(verb, panel, route, expected=None):
            for attempt in range(3):
                offset = log.stat().st_size
                if verb == "Custom" or (verb == "LookAt" and attempt):
                    _run(["xdotool", "key", "x" if verb == "Custom" else "l"], timeout=5)
                else:
                    _click(*VERBS[verb])

                def selected():
                    found = [int(n) for n in re.findall(r"Area=1 cmd=(\d+) button=", read_since(offset))]
                    return commands[verb] in found

                if wait_until(selected, 1.4):
                    break
            else:
                raise AssertionError((verb, "selection", read_since(offset).splitlines()[-25:]))
            center, ident = panels[panel]
            offset = log.stat().st_size
            _click(*center)
            number = fallback if route == "default" else ident
            complete = rf"Script {number}, offset [^:]+: \[[0-9a-fA-F]+\] o6_stopObjectCode\(\)"
            wait_until(lambda: bool(re.search(complete, read_since(offset))), 21, f"{panel}-{verb}-{route}")
            recent = read_since(offset)
            if route == "explicit":
                assert not re.search(rf"Script {fallback}, offset", recent), (verb, panel, recent.splitlines()[-30:])
            if expected:
                actual = re.findall(r"DEBUG: (AS_VFB_[A-Z]+)", recent)
                assert actual == ["AS_VFB_" + expected], (verb, panel, expected, actual)
                observed.append(expected)

        def measure(expected):
            press("Close", "status", "explicit", expected)

        press("LookAt", "alarm", "explicit", "READY")
        measure("BASE")
        press("Pull", "relay", "explicit")
        measure("BASE")
        press("Open", "status", "default")
        measure("OPEN")
        press("Open", "status", "explicit", "MATCH")
        measure("OPEN")
        press("Custom", "status", "default")
        measure("CUSTOM")
        press("Pull", "status", "default")
        measure("GENERAL")
        press("Close", "alarm", "default")
        measure("DOORCLOSED")
        press("Open", "alarm", "default")
        measure("GENERAL")
        assert observed == ["READY", "BASE", "BASE", "OPEN", "MATCH", "OPEN", "CUSTOM", "GENERAL", "DOORCLOSED", "GENERAL"]
        return {"paths": observed, "default_script": fallback}

    result = run(game, output / "observed", game / "project.json", service_observer=witness,
                 service_check_only=True, engine_debug=9)
    ref = run(game, output / "reference", game / "project.json")
    assert result["service_check_passed"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "fallback-by-verb-native.json").write_text(json.dumps({
        **report, **result["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True,
        "linked_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
