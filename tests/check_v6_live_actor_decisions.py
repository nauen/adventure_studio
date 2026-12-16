"""Author three live checks in Station 7 and replay the identical Studio export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, BranchCue
from adventure_studio.scumm_frame_wait import FRAME_WAIT_KIND, WaitScriptUpdates
from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, duplicate_sequence_variant, edit_room_cue_action,
    replace_sequence_step, save_room_cue, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
CUE, ROBOT, DISPLAY = "Wartungsweg beobachten", "SpeakerRobot", "Wartungsroboter"
RESULT = "WegErgebnis"
MARKER = "AS_ROBOT_DECISION_"
CHANGES = (
    (4, "actor-moving", "Figur: in Bewegung (1 = ja, 0 = nein)", 1, "==", "gleich"),
    (6, "actor-moving", "Figur: in Bewegung (1 = ja, 0 = nein)", 0, "==", "gleich"),
    (7, "actor-position-x", "Figur: Position X im eigenen Raum", 64, "<=", "höchstens"),
)


def fixture(work):
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), work))
    raw, cue = save_room_cue(raw, ROOM, None, CUE)

    def append(project, kind, **fields):
        return edit_room_cue_action(project, ROOM, cue, "steps", "append", kind=kind, **fields)

    for step, kind, fields in (
        (1, "Spielvariable setzen", dict(target_id="var:" + RESULT, amount=0)),
        (2, "Actor laufen lassen", dict(target_id=ROBOT, x=56, y=135)),
        (3, FRAME_WAIT_KIND, dict(amount=4)),
        (4, BRANCH_CUE_KIND, {}),
        (5, "Auf Actor warten", dict(target_id=ROBOT)),
        (6, BRANCH_CUE_KIND, {}),
        (7, BRANCH_CUE_KIND, {}),
    ):
        if kind != BRANCH_CUE_KIND:
            raw = append(raw, kind, **fields)
        else:
            # An already-authored but deliberately false comparison. The
            # browser edits all three actual predicates, never their results.
            raw = append(raw, kind, target_id="var:" + RESULT, amount=-1)
            raw = append(raw, "Spielvariable ändern", target_id="var:" + RESULT,
                         amount={4: 1, 6: 2, 7: 4}[step], branch_path=((step - 1, "when_true"),))
    raw = append(raw, "Spielvariable ändern", target_id="var:" + RESULT, amount=8)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", DEBUG_CHECKPOINT_KIND, None, None, None, None,
                               subtitle=MARKER + "START")
    key = f"{ROOM}|{PANEL}|Pull"
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", DEBUG_CHECKPOINT_KIND, None, None, None, None,
                               subtitle=MARKER + "BASE")
    raw = set_sequence_condition(raw, key, "var:" + RESULT, 0)
    base, = (value for _, value in sequence_choices(raw) if value.startswith(key + "|var:" + RESULT + "|0"))
    for value, label in ((8, "PLACEHOLDER"), (14, "SECOND"), (15, "ALL")):
        raw = duplicate_sequence_variant(raw, base, "var:" + RESULT, value)
        identity, = (ref for _, ref in sequence_choices(raw) if ref.startswith(key + f"|var:{RESULT}|{value}"))
        raw = replace_sequence_step(raw, identity, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None,
                                    subtitle=MARKER + label)
    return story, raw


def verify(raw, *, prior=False):
    cue, = (c for c in parse_document(raw).room_cues if c.label == CUE and c.room == ROOM)
    assert len(cue.steps) == 8
    assert cue.steps[2] == (DelayStep(1) if prior else WaitScriptUpdates(4))
    for position, kind, _, value, operator, _ in CHANGES:
        branch = cue.steps[position - 1]
        assert isinstance(branch, BranchCue)
        assert (branch.name, branch.operator, branch.value) == (f"{kind}:{ROBOT}", operator, value)
        assert not branch.when_false and branch.when_true[0].value == {4: 1, 6: 2, 7: 4}[position]
    assert cue.steps[-1].value == 8


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    frozen = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    if frozen is None:
        story, raw = fixture(output)
        seed.write_text(canonical_studio_project(story, raw))
    else:
        story, raw = parse_studio_project(frozen.read_text())
        verify(raw, prior=True)
        frozen_cue, = (c for c in parse_document(raw).room_cues if c.label == CUE and c.room == ROOM)
        expected = edit_room_cue_action(raw, ROOM, frozen_cue.id, "steps", "replace", 2,
                                        kind=FRAME_WAIT_KIND, amount=4)
        seed.write_bytes(frozen.read_bytes())
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, destination in ((1440, seed, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for url in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{url}/**", lambda route: route.abort())
            try:
                open_project(page, start, mobile=width == 430)
                select(page, "native-room", ROOM)
                select(page, "room-cue-select", CUE)
                target = page.locator("#room-cue-target [role=combobox]")
                amount = page.locator("#room-cue-value input")
                comparison = page.locator("#room-cue-comparison [role=combobox]")

                def pick(number):
                    page.locator("#room-cue-step [role=combobox]").click()
                    page.locator("#room-cue-step").get_by_role("option", name=re.compile(rf"^{number}\. ")).click()

                if frozen is not None:
                    pick(3)
                    action = page.locator("#room-cue-action [role=combobox]")
                    if width == 1440:
                        expect(action).to_have_value("Warten")
                        expect(amount).to_have_value("1")
                        select(page, "room-cue-action", FRAME_WAIT_KIND)
                        expect(page.locator("#room-cue-value")).to_contain_text("Spielbilder")
                        amount.fill("4")
                        amount.press("Tab")
                        page.locator("#room-cue-replace").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Aktionen gespeichert: 8 Schritte.")
                        pick(3)
                    expect(action).to_have_value(FRAME_WAIT_KIND)
                    expect(amount).to_have_value("4")

                for index, _, caption, value, _, comparison_label in CHANGES:
                    label = f"{caption}: {DISPLAY}"
                    pick(index)
                    expect(page.locator("#room-cue-action [role=combobox]")).to_have_value(BRANCH_CUE_KIND)
                    if width == 1440 and frozen is None:
                        expect(target).to_have_value(RESULT)
                        expect(amount).to_have_value("-1")
                        select(page, "room-cue-target", label)
                        select(page, "room-cue-comparison", comparison_label)
                        amount.fill(str(value))
                        amount.press("Tab")
                        page.locator("#room-cue-replace").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Aktionen gespeichert: 8 Schritte.")
                        # Read the saved file now; a repeated status alone cannot prove the write.
                        checkpoint = (destination if index == CHANGES[-1][0]
                                      else output / f"decision-{index}.studio.json")
                        download(page, "studio-project-save", "studio-project-download", checkpoint)
                        _, partial = parse_studio_project(checkpoint.read_text())
                        current = next(c for c in parse_document(partial).room_cues if c.label == CUE)
                        assert current.steps[index - 1].value == value
                    else:
                        expect(target).to_have_value(label)
                        expect(amount).to_have_value(str(value))
                        expect(comparison).to_have_value(comparison_label)
                if frozen is not None or width != 1440:
                    download(page, "studio-project-save", "studio-project-download", destination)
                saved_story, saved_raw = parse_studio_project(destination.read_text())
                assert saved_story == story
                if frozen is not None:
                    assert parse_document(saved_raw) == parse_document(expected)
                verify(saved_raw)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failed-{width}.png"), timeout=10000)
                (output / f"failed-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == mobile.read_bytes()
    if frozen is not None:
        assert saved.read_bytes() != frozen.read_bytes()
    archive = output / "430.zip"
    assert (output / "1440.zip").read_bytes() == archive.read_bytes()
    with ZipFile(archive) as bundle:
        verify(bundle.read("project.json").decode())
    (output / "browser-actor-decisions.json").write_text(json.dumps({
        "reopen_width": 430, "project_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_station_probe import PANELS, run as station
    from check_v6_named_native_inspection import extract
    from replay_station_authored_animation_marker import click
    from replay_station_cue_capture import VERBS

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    files = extract(archive, output / "game")

    def observe(folder, process):
        log = folder / "scummvm.log"

        def press(verb):
            click(VERBS[verb])
            click(PANELS["status"][2])

        def wait(expected):
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                assert process.poll() is None
                actual = re.findall(r"DEBUG: (AS_ROBOT_DECISION_[A-Z]+)", log.read_text(errors="replace"))
                assert actual == expected[:len(actual)], (actual, expected)
                if actual == expected:
                    return
                time.sleep(.10)
            raise AssertionError(f"Missing native result: {expected}")

        press("Pull")
        wait([MARKER + "BASE"])
        press("Open")
        wait([MARKER + "BASE", MARKER + "START"])
        time.sleep(8)
        press("Pull")
        expected = [MARKER + key for key in ("BASE", "START", "ALL")]
        wait(expected)
        # Re-run the same cue with the robot already at its goal. The
        # standing and position branches still pass; the moving arm must not.
        press("Open")
        wait(expected + [MARKER + "START"])
        time.sleep(8)
        press("Pull")
        expected += [MARKER + key for key in ("START", "SECOND")]
        wait(expected)
        return {"Direct movement and destination on first run": 15,
                "No movement when already at goal": 14, "observed": expected}

    evidence = station(files, output / "decisions", files / "project.json", service_check_only=True,
                       service_observer=observe, engine_debug=True)
    assert evidence["service_check_passed"]
    ends = station(files, output / "both-endings", files / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-decisions.json").write_text(json.dumps({
        **evidence["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
