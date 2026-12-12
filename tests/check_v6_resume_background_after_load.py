"""Normal Studio authors a suspended routine whose own live state survives loading."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_cue_local_layout import CUE_TEMPORARY_LABELS
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, duplicate_sequence_variant,
    edit_room_cue_action, replace_sequence_step, save_room_cue, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from test_native_scripted_checkpoint import LOAD, SAVE

ROOM, PANEL = "Service", "StatusPanel"
CUE, TEMP, SLOT = "Prüflauf fortsetzen", "Messergebnis", 9
RESULT, STARTS = "var:CheckpointProbeResult", "var:CheckpointProbeStarts"
PENDING, FINISHED = "AS_RESUME_BACKGROUND_PENDING", "AS_RESUME_BACKGROUND_FINISHED"
KIND = {op: label for label, op in CUE_TEMPORARY_LABELS.items()}


def build_fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, CUE, scope="game")
    for kind, target, amount in (
        ("Spielvariable ändern", STARTS, 1),
        (KIND["set"], TEMP, 41),
        ("Warten", None, 18),
        (KIND["add"], TEMP, 1),
    ):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                   kind=kind, target_id=target, amount=amount)
    for verb, label, target, amount in (
        ("Pull", ROOM_CUE_START, cue, None), ("Open", SAVE, None, SLOT), ("Close", LOAD, None, SLOT),
    ):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, label, None, None, target, amount)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle=PENDING)
    look = f"{ROOM}|{PANEL}|LookAt"
    raw = set_sequence_condition(raw, look, RESULT, 0, second_target=STARTS, second_value=1)
    [pending] = [ref for _, ref in sequence_choices(raw) if ref.startswith(look + "|" + RESULT + "|0")]
    raw = duplicate_sequence_variant(raw, pending, RESULT, 42, second_target=STARTS, second_value=1)
    [finished] = [ref for _, ref in sequence_choices(raw) if ref.startswith(look + "|" + RESULT + "|42")]
    raw = replace_sequence_step(raw, finished, 0, DEBUG_CHECKPOINT_KIND, None, None, None, None,
                                None, None, "S", FINISHED)
    return story, raw, cue


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, cue = build_fixture()
    source, desktop, mobile = [output / file for file in ("source.studio.json", "desktop.studio.json", "mobile.studio.json")]
    source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    result = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                  kind=KIND["publish"], target_id=RESULT, source=TEMP)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, desktop)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "room-cue-select", CUE)
                if width == 1440:
                    select(page, "room-cue-action", KIND["publish"])
                    select(page, "room-cue-target", RESULT.removeprefix("var:"))
                    select(page, "room-cue-source", TEMP)
                    page.locator("#room-cue-add").click()
                    expect(page.locator("#room-cue-status textarea, #room-cue-status input")).to_have_value(
                        re.compile("Aktionen gespeichert: 5 Schritt"))
                select(page, "room-cue-step", f"5. {KIND['publish']}: {TEMP} → {RESULT.removeprefix('var:')}")
                expect(page.locator("#room-cue-source input").first).to_have_value(TEMP)
                saved = desktop if width == 1440 else mobile
                download(page, "studio-project-save", "studio-project-download", saved)
                assert parse_studio_project(saved.read_text()) == (story, result)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert desktop.read_bytes() == mobile.read_bytes()


def native(output):
    from adventure_studio.scumm_dialogue_probe import _click, _run
    from adventure_studio.scumm_station_probe import PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        saves = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
        checkpoint = saves / f"tentacle.c{SLOT:02d}"
        assert not checkpoint.exists()
        log = folder / "scummvm.log"

        def markers():
            assert process.poll() is None
            return re.findall(r"DEBUG: (AS_RESUME_BACKGROUND_[A-Z]+)", log.read_text(errors="replace"))

        def press(name):
            _click(*VERBS[name])
            time.sleep(.2)
            _click(*PANELS["status"][2])
            _run(["xdotool", "mousemove", "10", "10"], timeout=5)

        def expect_marker(expected, timeout=30):
            initial = markers()
            until = time.monotonic() + timeout
            while time.monotonic() < until:
                press("LookAt")
                time.sleep(.9)
                future = markers()[len(initial):]
                if future and future[-1] == expected:
                    return
            raise AssertionError((expected, markers()))

        press("Pull")
        expect_marker(PENDING, 8)
        press("Open")
        until = time.monotonic() + 8
        while not checkpoint.is_file() and time.monotonic() < until:
            time.sleep(.1)
        assert checkpoint.is_file() and checkpoint.stat().st_size
        assert FINISHED not in markers()
        saved_hash = sha256(checkpoint.read_bytes()).hexdigest()
        expect_marker(FINISHED)
        press("Close")
        time.sleep(2)
        expect_marker(PENDING, 8)
        expect_marker(FINISHED)
        assert sha256(checkpoint.read_bytes()).hexdigest() == saved_hash
        return {"starts_before_and_after_load": 1, "result_sequence": [0, 42, 0, 42],
                "markers": markers(), "saved_slot": SLOT, "saved_sha256": saved_hash}

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = run(game, output / "observed", game / "project.json", service_observer=witness,
                   service_check_only=True, engine_debug=True)
    reference = run(game, output / "reference", game / "project.json")
    assert observed["service_check_passed"]
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "resume-background.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest()
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
