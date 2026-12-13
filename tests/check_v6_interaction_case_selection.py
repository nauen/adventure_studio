"""Normal Studio authoring and native puzzle paths for interaction case selection."""
from hashlib import sha256
import json
import re
from pathlib import Path
import sys
import time

from adventure_studio.scumm_cue_cases import CASES_CUE_KIND, CueCases
from adventure_studio.scumm_project import DelayStep, SetGameVariableStep, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, duplicate_sequence_variant, edit_room_cue_action,
    replace_sequence_step, save_room_cue, sequence_choices,
)
from gradio_browser_v6_interaction_live_branch import BRANCH, FINISHED, LABEL, PANEL, READY, RESULT, ROOM, START, fixture

ROOT = "interaction-decision"
HEADING = f"Nach {READY} verzweigen: 1, 2 / Sonst"
EMPTY = "AS_INTERACT_EMPTY"


def seed():
    story, raw = fixture(timed=True)
    raw, cue = save_room_cue(raw, ROOM, None, "Leerer Prüffall", continue_during_scene=True)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=2)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                               target_id="var:" + READY, amount=2)
    raw = append_sequence_step(raw, ROOM, PANEL, "Push", ROOM_CUE_START, None, None, cue, None)
    look = f"{ROOM}|{PANEL}|LookAt|var:{RESULT}|"
    source = next(k for _, k in sequence_choices(raw) if k.startswith(look + "11"))
    raw = duplicate_sequence_variant(raw, source, "var:" + RESULT, 0,
                                     second_target="var:" + FINISHED, second_value=1)
    empty = next(k for _, k in sequence_choices(raw) if k.startswith(look + "0"))
    raw = replace_sequence_step(raw, empty, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None, subtitle=EMPTY)
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_raw_pcm_sound import open_project
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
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
                select(page, "native-condition-sequence", LABEL)
                field = page.locator(f"#{ROOT}-source").get_by_role("textbox")
                if width == 1440:
                    select(page, ROOT + "-kind", CASES_CUE_KIND)
                    select(page, ROOT + "-target", READY)
                    expect(field).to_have_accessible_name("Fallwerte, durch Kommas getrennt")
                    field.fill("1, 2")
                    page.locator(f"#{ROOT}-add").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(HEADING))
                    for index in (9, 8, 7):
                        select(page, ROOT + "-step", f"{index} · {HEADING}")
                        page.locator(f"#{ROOT}-up").click()
                        expect(page.locator(f"#{ROOT}-step").get_by_role("combobox")).to_have_value("")
                    for arm, actions in (
                        ("Bei 1", (("Spielvariable ändern", "10"), ("Warten", "5"), ("Spielvariable ändern", "1"))),
                        ("Sonst", (("Spielvariable ändern", "20"),)),
                    ):
                        select(page, ROOT + "-arm", f"6 · {arm}: {READY}")
                        for index, (action, value) in enumerate(actions, 1):
                            select(page, ROOT + "-kind", action)
                            waiting = action == "Warten"
                            expect(field).to_have_accessible_name("Sekunden" if waiting else "Ganze Zahl")
                            if not waiting:
                                select(page, ROOT + "-target", RESULT)
                            field.fill(value)
                            expect(field).to_have_value(value)
                            page.locator(f"#{ROOT}-add").click()
                            expect(field).to_have_value("")
                            steps = page.locator(f"#{ROOT}-step")
                            dropdown = steps.get_by_role("combobox")
                            dropdown.click()
                            name = f"Warten: {value} s" if waiting else f"Spielvariable {RESULT}: Änderung +{value}"
                            expect(steps.get_by_role("option", name=f"{index} · {name}", exact=True)).to_be_visible()
                            dropdown.press("Escape")
                    file = saved
                else:
                    select(page, ROOT + "-step", f"6 · {HEADING}")
                    expect(field).to_have_value("1, 2")
                    select(page, ROOT + "-arm", f"6 · Bei 2: {READY}")
                    expect(page.locator(f"#{ROOT}-step").get_by_role("combobox")).to_have_value("")
                    file = output / "mobile.studio.json"
                download(page, "studio-project-save", "studio-project-download", file)
                saved_story, stored = parse_studio_project(file.read_text())
                assert saved_story == story
                seq = next(s for s in parse_document(stored).interaction_sequences
                           if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))
                case = seq.steps[5]
                assert isinstance(case, CueCases) and case.name == READY
                assert [arm.value for arm in case.cases] == [1, 2] and not case.cases[1].steps
                assert [type(step) for step in case.cases[0].steps] == [SetGameVariableStep, DelayStep, SetGameVariableStep]
                assert [step.value for step in case.otherwise] == [20]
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
    from replay_v6_interaction_live_branch import observe

    def witness(folder, process):
        details = observe(folder, process, timed=True)
        log = folder / "scummvm.log"

        def markers():
            assert process.poll() is None
            return re.findall(r"DEBUG: (AS_INTERACT_[A-Z]+)", log.read_text(errors="replace"))

        old = markers()
        def press(position):
            _click(*position)
            time.sleep(.15)
            _click(*PANELS["status"][2])

        def wait(suffix):
            until = time.monotonic() + 8
            while time.monotonic() < until:
                seen = markers()[len(old):]
                assert seen == suffix[:len(seen)], (suffix, seen)
                if seen == suffix:
                    return
                time.sleep(.08)
            raise AssertionError((suffix, markers()))

        press((420, 534))  # Push starts the native signal for case 2.
        press(VERBS["Pull"])
        wait([START, BRANCH])
        time.sleep(3.2)
        press(VERBS["LookAt"])
        wait([START, BRANCH, EMPTY])
        return {**details, "empty_case_skips_default": True}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "observed", game / "project.json", service_observer=witness,
                   service_check_only=True, engine_debug=True)
    reference = run(game, output / "reference", game / "project.json")
    assert observed["service_check_passed"]
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "interaction-cases.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": stock}[sys.argv[1]](Path(sys.argv[2]))
