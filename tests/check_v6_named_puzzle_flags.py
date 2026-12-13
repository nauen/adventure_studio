"""Author native puzzle flags in the regular Studio and replay that export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document, puzzle_flag_reference
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project
from check_v6_named_native_inspection import extract

ROOM, PANEL = "Service", "StatusPanel"
SEAL = "Siegel geprüft"


def fixture(output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                               None, None, "var:FlagControl", 37)
    for verb in ("Open", "Close", "Pull", "LookAt"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, DEBUG_CHECKPOINT_KIND,
                                   None, None, None, None, subtitle="FLAG_UI_" + verb.upper())
    initial = output / "initial.studio.json"
    initial.write_text(canonical_studio_project(story, raw))
    return initial, story


def browser(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    seed, story = fixture(output)
    saved, mobile = (output / name for name in ("saved.studio.json", "mobile.studio.json"))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, dest in ((1440, seed, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                status = page.locator("#native-project-report textarea, #native-project-report input")
                steps = page.locator("#native-action-steps textarea, #native-action-steps input")

                def select(control, label, search=False):
                    wrapper = page.locator(f"#{control}")
                    field = wrapper.get_by_role("combobox")
                    if field.input_value() != label:
                        field.click()
                        if search:
                            field.fill(label)
                            field.press("ArrowDown")
                        wrapper.get_by_role("option", name=label, exact=True).click()
                    expect(field).to_have_value(label)

                def add(verb, kind, name, summary):
                    select("native-room", ROOM)
                    select("native-hotspot", PANEL)
                    select("native-action-verb", verb)
                    select("native-action-kind", kind, search=True)
                    target = page.locator("#native-action-target").get_by_role("combobox")
                    expect(target).to_have_accessible_name("Spielmarke wählen oder benennen")
                    target.click()
                    target.fill(name)
                    target.press("Enter")
                    expect(target).to_have_value(name)
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile(summary))

                def select_guard(verb, flag, edit, second=None):
                    seq_dropdown = page.locator("#native-condition-sequence").get_by_role("combobox")
                    seq_dropdown.click()
                    option = page.locator("#native-condition-sequence").get_by_role("option").filter(
                        has_text=f"{ROOM} / {PANEL} / {verb} ")
                    expect(option).to_have_count(1)
                    option.click()
                    if edit:
                        select("native-condition-object", f"{flag}: gesetzt", search=True)
                        if second:
                            select("native-second-target", second, search=True)
                        page.locator("#native-condition-save").click()
                        expect(status).to_have_value(re.compile("Bedingung.*gespeichert|Interaktionsablauf.*validiert"))
                    expect(page.locator("#native-condition-object").get_by_role("combobox")).to_have_value(
                        f"{flag}: gesetzt")
                    expect(page.locator("#native-condition-state")).to_be_hidden()
                    if second:
                        expect(page.locator("#native-second-target").get_by_role("combobox")).to_have_value(second)
                        expect(page.locator("#native-second-value")).to_be_hidden()

                open_project(page, start, width == 430)
                if width == 1440:
                    add("Open", "Spielmarke setzen", SEAL, f"Spielmarke {SEAL} setzen")
                    add("Pull", "Spielmarke zurücksetzen", SEAL, f"Spielmarke {SEAL} zurücksetzen")
                    add("Pull", "Spielmarke setzen", "Backup", "Spielmarke Backup setzen")
                select_guard("Close", SEAL, width == 1440)
                select_guard("LookAt", "Backup", width == 1440, second=f"{SEAL}: nicht gesetzt")
                download(page, "studio-project-save", "studio-project-download", dest)
                saved_story, raw = parse_studio_project(dest.read_text())
                assert saved_story == story
                doc = parse_document(raw)
                actions = {s.verb: s for s in doc.interaction_sequences if (s.room, s.hotspot_id) == (ROOM, PANEL)}
                assert actions["Close"].condition_variable == puzzle_flag_reference(SEAL) and actions["Close"].condition_state == 1
                assert actions["LookAt"].condition_variable == "flag:Backup" and actions["LookAt"].condition_state == 1
                assert (actions["LookAt"].condition_second_target, actions["LookAt"].condition_second_value,
                        actions["LookAt"].condition_join) == ("var:" + puzzle_flag_reference(SEAL), 0, "and")
                assert [(s.name, s.value) for s in actions["Pull"].steps if hasattr(s, "name")] == [
                    (puzzle_flag_reference(SEAL), 0), ("flag:Backup", 1)]
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"))
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()
    print("browser export SHA-256:", sha256((output / "430.zip").read_bytes()).hexdigest())


def native(output):
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, run
    from replay_station_cue_capture import VERBS

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")

    def witness(folder, process, verbs):
        log = folder / "scummvm.log"
        marks = []
        for verb in verbs:
            offset = log.stat().st_size
            _click(*VERBS[verb])
            time.sleep(.25)
            _click(*PANELS["status"][2])
            deadline = time.monotonic() + 16
            match = ("DEBUG: FLAG_UI_" + verb.upper() + "\n").encode()
            while process.poll() is None and time.monotonic() < deadline:
                with log.open("rb") as stream:
                    stream.seek(offset)
                    if match in stream.read():
                        marks.append(verb)
                        break
                time.sleep(.1)
            else:
                raise RuntimeError(f"Native marker missing: {verb}")
        return marks

    ref = run(game, output / "reference", game / "project.json", engine_debug=9,
              service_observer=lambda folder, proc: witness(folder, proc, ("Open", "Close", "Pull", "LookAt")),
              loaded_service_observer=lambda folder, proc: witness(folder, proc, ("LookAt",)))
    assert ref["service_observation"] == ["Open", "Close", "Pull", "LookAt"]
    assert ref["loaded_service_observation"] == ["LookAt"]
    assert ref["passed"] and ref["native_both_endings_same_visible_consequence"] and ref["native_checkpoint_unchanged"]
    (output / "native-flag-studio-proof.json").write_text(json.dumps({
        "passed": True, "markers": ref["service_observation"],
        "markers_after_native_save_and_room_return": ref["loaded_service_observation"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
