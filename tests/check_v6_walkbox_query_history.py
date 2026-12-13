"""Remove, undo, redo and reopen a real actor route's geometric query."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_box_queries import ROOM_BOX_ACTIONS, RoomBoxQueryKind, SampleRoomBoxStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, author_room_walkbox, duplicate_sequence_variant, replace_sequence_step,
    set_sequence_condition,
)
from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices
from examples.build_station import EXAMPLE, author_project

ROOM, TARGET, VALUE = "Service", "StatusPanel", "var:OnEastPath"
RIGHT, WRONG = 54, 27


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    home = next(room for room in parse_document(raw).rooms if room.name == ROOM)
    assert len(home.walkboxes) == 1
    raw = author_room_walkbox(raw, ROOM, 2, "36,18; 66,18; 66,46; 36,46")
    raw = author_room_walkbox(raw, ROOM, 3, "200,18; 240,18; 240,46; 200,46")
    choices = tuple(value for _, value in walkbox_condition_choices(parse_document(raw), ROOM))
    kind = next(label for label, mode in ROOM_BOX_ACTIONS.items() if mode is RoomBoxQueryKind.CONTAINS)
    raw = append_sequence_step(raw, ROOM, TARGET, "Open", kind, choices[2], None,
                               VALUE, None, 215, 30)
    key = f"{ROOM}|{TARGET}|LookAt"
    raw = append_sequence_step(raw, ROOM, TARGET, "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, 120, WRONG, subtitle="FALSCHE LAUFZONE")
    raw = set_sequence_condition(raw, key, VALUE, 0)
    raw = duplicate_sequence_variant(raw, f"{key}|{VALUE}|0", VALUE, 1)
    raw = replace_sequence_step(raw, f"{key}|{VALUE}|1", 0, "Raummeldung anzeigen",
                                None, None, None, None, 120, RIGHT, "S", "OSTBEREICH GEFUNDEN")
    return story, raw


def verify(raw, expected):
    document = parse_document(raw)
    room = next(room for room in document.rooms if room.name == ROOM)
    assert len(room.walkboxes) == expected
    step, = [step for sequence in document.interaction_sequences if sequence.room == ROOM
             and sequence.hotspot_id == TARGET and sequence.verb == "Open"
             for step in sequence.steps if isinstance(step, SampleRoomBoxStep)]
    assert step.query.box == expected
    polygon = room.walkboxes[step.query.box - 1]
    assert polygon.corners == ((200, 18), (240, 18), (240, 46), (200, 46))


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_lighthouse import await_walkbox_selection
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file = output / "source.studio.json"
    input_file.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    final = output / "restored.studio.json"
    with sync_playwright() as pw:
        engine = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, input_file), (430, final)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                status = page.locator("#native-project-report textarea, #native-project-report input")
                undo = page.locator("#native-walkbox-history-undo")
                redo = page.locator("#native-walkbox-history-redo")
                index = page.locator("#native-walkbox-index input")

                def snapshot(name, expected):
                    dest = output / f"{name}.studio.json"
                    download(page, "studio-project-save", "studio-project-download", dest)
                    actual_story, native = parse_studio_project(dest.read_text(encoding="utf-8"))
                    assert actual_story == story
                    verify(native, expected)
                    return dest

                if width == 1440:
                    index.fill("2")
                    await_walkbox_selection(page, ROOM, 2)
                    page.locator("#native-walkbox-remove").click()
                    expect(status).to_have_value(f"Walkbox 2 aus {ROOM} entfernt.")
                    snapshot("removed", 2)
                    undo.click()
                    expect(status).to_have_value(re.compile("Laufzonen-Änderung rückgängig gemacht"))
                    snapshot("first-undo", 3)
                    redo.click()
                    expect(status).to_have_value(re.compile("Laufzonen-Änderung wiederholt"))
                    snapshot("redone", 2)
                    undo.click()
                    expect(status).to_have_value(re.compile("Laufzonen-Änderung rückgängig gemacht"))
                    assert snapshot("restored", 3) == final
                    assert digest(final) == digest(input_file)
                else:
                    expect(undo).to_be_disabled()
                    expect(redo).to_be_disabled()
                    assert digest(snapshot("mobile", 3)) == digest(final)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()


def native(output):
    from PIL import ImageGrab
    from adventure_studio.scumm_dialogue_probe import _run
    from adventure_studio.scumm_station_probe import PANELS, run
    from check_v6_named_native_inspection import extract
    from replay_station_cue_capture import VERBS
    import os

    def observe(folder, process):
        def frame():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def wait_for_notice():
            idle = frame()
            x, y = PANELS["status"][2]
            _run(["xdotool", "mousemove", str(x), str(y), "sleep", ".25", "click", "3",
                  "sleep", ".25", "mousemove", "10", "10"], timeout=5)
            limit = time.monotonic() + 8
            while time.monotonic() < limit:
                current = frame()
                scores = {}
                for key, row in (("correct", RIGHT), ("wrong", WRONG)):
                    box = (428, 184 + 2*row - 5, 720, 184 + 2*row + 28)
                    glyph = (65, 129, 189)
                    scores[key] = sum(a != glyph and b == glyph for a, b in
                                      zip(idle.crop(box).getdata(), current.crop(box).getdata()))
                if max(scores.values()) >= 75:
                    current.save(folder / f"query-{len(list(folder.glob('query-*.png')))}.png")
                    return max(scores, key=scores.get)
                time.sleep(.075)
            raise AssertionError("Native query notice was not rendered")

        assert wait_for_notice() == "wrong"
        time.sleep(2.4)
        vx, vy = VERBS["Open"]
        x, y = PANELS["status"][2]
        _run(["xdotool", "mousemove", str(vx), str(vy), "sleep", ".25", "click", "1",
              "sleep", ".24", "mousemove", str(x), str(y), "sleep", ".25", "click", "1",
              "sleep", ".2", "mousemove", "10", "10"], timeout=5)
        time.sleep(1.7)
        assert wait_for_notice() == "correct"
        return {"query_results": [0, 1]}

    archive = output / "430.zip"
    assert digest(archive) == digest(output / "1440.zip")
    game = extract(archive, output / "linked")
    observed = run(game, output / "observed", game / "project.json", service_observer=observe, service_check_only=True)
    assert observed["service_check_passed"]
    reference = run(game, output / "reference", game / "project.json")
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "walkbox-query-history.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": digest(archive), "linked_sha256": {p.name: digest(p) for p in game.glob("tentacle.00?")},
    }, indent=2) + "\n")

if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
