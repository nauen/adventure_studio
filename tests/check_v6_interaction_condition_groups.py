"""Author a grouped puzzle guard in the regular UI and play the same export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step, sequence_choices, set_sequence_condition,
)
from gradio_browser_v6_interaction_live_branch import PANEL, ROOM


VARS = ("GroupPermit", "GroupManual", "GroupSeal")
MATCH, FALLBACK = "AS_GROUP_MATCH", "AS_GROUP_FALLBACK"
PREFIX = f"{ROOM}|{PANEL}|LookAt"
PREVIEW = "(1 ODER (2 UND 3))"


def guard_choices(raw):
    return next((label, key) for label, key in sequence_choices(raw) if key.startswith(PREFIX + "|var:GroupPermit|"))


def seed():
    from tempfile import TemporaryDirectory
    from examples.build_station import EXAMPLE, author_project

    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, values in (("Open", (1, 0, 0)), ("Push", (0, 1, 0)),
                         ("Close", (0, 0, 1)), ("Pull", (0, 1, 1))):
        for name, value in zip(VARS, values, strict=True):
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                       None, None, "var:" + name, value)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=FALLBACK)
    raw = duplicate_sequence_variant(raw, PREFIX, "var:" + VARS[0], 1)
    raw = replace_sequence_step(raw, guard_choices(raw)[1], 0, DEBUG_CHECKPOINT_KIND,
                                None, None, None, None, subtitle=MATCH)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_raw_pcm_sound import open_project
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    main, manual, seal = VARS
    before, base = guard_choices(raw)
    expected = set_sequence_condition(raw, base, "var:" + main, 1, "==", "var:" + manual, 1, "==", "or",
                                      additional_conditions=(("and", "var:" + seal, "==", 1),),
                                      condition_groups=((1, 2),))
    after, _ = guard_choices(expected)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                select(page, "native-condition-sequence", before if width == 1440 else after)
                select(page, "native-condition-object", f"Variable: {main}")
                expect(page.locator("#native-condition-state input")).to_have_value("1")
                preview = page.locator("#native-condition-group-preview")
                root = page.locator("#native-condition-groups")
                if width == 1440:
                    select(page, "native-second-target", f"Variable: {manual}")
                    page.locator("#native-second-value input").fill("1")
                    select(page, "native-condition-join", "ODER")
                    select(page, "native-condition-row-target", f"Variable: {seal}")
                    page.locator("#native-condition-row-value input").fill("1")
                    page.locator("#native-condition-row-apply").click()
                    expect(preview).to_contain_text("((1 ODER 2) UND 3)")
                    select(page, "native-condition-group-first", f"2. Variable: {manual}")
                    select(page, "native-condition-group-last", f"3. Variable: {seal}")
                    root.get_by_role("button", name="Zeilen gruppieren").click()
                    expect(preview).to_contain_text(PREVIEW)
                    # Dissolving a group does not remove any comparison.
                    select(page, "native-condition-group-pick", "Zeilen 2 bis 3")
                    root.get_by_role("button", name="Gruppe auflösen").click()
                    expect(preview).to_contain_text("((1 ODER 2) UND 3)")
                    select(page, "native-condition-group-first", f"2. Variable: {manual}")
                    select(page, "native-condition-group-last", f"3. Variable: {seal}")
                    root.get_by_role("button", name="Zeilen gruppieren").click()
                    expect(preview).to_contain_text(PREVIEW)
                    page.locator("#native-condition-save").click()
                    expect(page.locator("#native-condition-sequence").get_by_role("combobox")).to_have_value(after)
                    path = saved
                else:
                    expect(preview).to_contain_text(PREVIEW)
                    select(page, "native-condition-group-pick", "Zeilen 2 bis 3")
                    picker = page.get_by_role("combobox", name="Vorhandene Gruppe", exact=True)
                    visible_group = picker.locator("xpath=ancestor::div[@id='native-condition-groups'][1]")
                    bounds = visible_group.bounding_box()
                    assert bounds and 0 <= bounds["x"] <= bounds["x"] + bounds["width"] <= 431, bounds
                    path = output / "mobile.studio.json"
                download(page, "studio-project-save", "studio-project-download", path)
                saved_story, content = parse_studio_project(path.read_text())
                assert saved_story == story and parse_document(content) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == (output / "mobile.studio.json").read_bytes()


def stock(output):
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        log = folder / "scummvm.log"
        observed = []

        def press(position):
            _click(*position)
            time.sleep(.15)
            _click(*PANELS["status"][2])

        for verb, result in ((None, FALLBACK), ("Open", MATCH), ("Push", FALLBACK),
                             ("Close", FALLBACK), ("Pull", MATCH)):
            if verb:
                press((420, 534) if verb == "Push" else VERBS[verb])
                time.sleep(.4)
            press(VERBS["LookAt"])
            observed.append(result)
            limit = time.monotonic() + 8
            while time.monotonic() < limit and process.poll() is None:
                actual = re.findall(r"DEBUG: (AS_GROUP_(?:MATCH|FALLBACK))", log.read_text(errors="replace"))
                assert actual == observed[:len(actual)], (verb, actual, observed)
                if actual == observed:
                    break
                time.sleep(.08)
            else:
                raise AssertionError((verb, observed))
        return {"paths": observed}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "observed", game / "project.json", service_observer=witness,
                   service_check_only=True, engine_debug=True)
    reference = run(game, output / "reference", game / "project.json")
    assert observed["service_check_passed"]
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "condition-groups.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": stock}[sys.argv[1]](Path(sys.argv[2]))
