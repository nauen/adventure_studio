"""One real editor action, one explicit action, two equivalent fallback clicks."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_project import OBJECT_FALLBACK_LABEL, OBJECT_FALLBACK_VERB

ROOM, PANEL = "Service", "StatusPanel"
NOTICES = (("LookAt", "LookAt", "INSPECT PANEL"),
           (OBJECT_FALLBACK_LABEL, OBJECT_FALLBACK_VERB, "TRY ANOTHER WAY"))
POSITION = (120, 54)
LINKED = ("tentacle.000", "tentacle.001")


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from adventure_studio.scumm_project import parse_document
    from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
    from adventure_studio.studio_project import parse_studio_project
    from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
    from examples.build_station import EXAMPLE, author_project
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("station.studio.json", "fallback.studio.json"))
    with TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)), encoding="utf-8")
    story, expected = parse_studio_project(source.read_text())
    for _, verb, message in NOTICES:
        expected = append_sequence_step(expected, ROOM, PANEL, verb, ROOM_NOTICE_KIND,
                                        None, None, None, None, *POSITION, subtitle=message)
    expect.set_options(timeout=60000)
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, path, archive in ((1440, source, "desktop.zip"), (430, saved, "adventure.zip")):
            page = chrome.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                select(page, "native-hotspot", PANEL)
                for label, _, message in NOTICES:
                    selection = f"{ROOM} / {PANEL} / {label}"
                    if width == 1440:
                        select(page, "native-action-verb", label)
                        # The action list virtualizes entries; type to reveal the notice.
                        kinds = page.locator("#native-action-kind")
                        field = kinds.get_by_role("combobox")
                        if field.input_value() != ROOM_NOTICE_KIND:
                            field.click()
                            # Gradio filters on real key events, not fill alone.
                            field.press("Control+a")
                            field.press_sequentially(ROOM_NOTICE_KIND)
                            kinds.get_by_role("option", name=ROOM_NOTICE_KIND, exact=True).click()
                        expect(field).to_have_value(ROOM_NOTICE_KIND)
                        for field, value in zip(("text", "x", "y"), (message, *POSITION), strict=True):
                            loc = page.locator(f"#native-notice-{field} input, #native-notice-{field} textarea")
                            loc.fill(str(value))
                            loc.press("Tab")
                        page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", selection + " [sonst/immer]")
                    expect(page.locator("#native-condition-selection textarea")).to_have_value(selection)
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(message))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_raw) == parse_document(expected)
                download(page, "native-game-export-button", "native-game-export-file", output / archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        chrome.close()
    game = output / "adventure.zip"
    assert game.read_bytes() == (output / "desktop.zip").read_bytes()
    with ZipFile(game) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {path: sha256(linked.read(path)).hexdigest() for path in LINKED}
    (output / "browser-fallback.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": files,
        "archive_sha256": sha256(game.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_binary import parse_chunks
    from adventure_studio.scumm_station_probe import PANELS, _click, run as station
    from replay_station_cue_capture import VERBS

    proof = json.loads((output / "browser-fallback.json").read_text())
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    archive = output / "adventure.zip"
    assert proof["passed"] and proof["reopen_width"] == 430
    assert digest(archive) == digest(output / "desktop.zip") == proof["archive_sha256"]
    assert digest(output / "fallback.studio.json") == proof["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "project.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == proof["linked_sha256"]

    data = bytes(n ^ 0x69 for n in (game / "tentacle.001").read_bytes())
    objects = [obj for root in parse_chunks(data) for lflf in root.find("LFLF")
               for room in lflf.find("ROOM") for obj in room.find("OBCD")]
    panel, = [obj for obj in objects for name in obj.find("OBNA")
              if data[name.offset+8:name.end].split(b"\0")[0] == b"Alarm quittieren"]
    verb, = panel.find("VERB")
    table = data[verb.offset+8:verb.end]
    ids = []
    pos = 0
    while table[pos]:
        ids.append(table[pos])
        pos += 3
    assert len(ids) == len(set(ids)) == 3 and 255 not in ids, ids

    def observe(path, process):
        def region():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop((410, 270, 790, 327))

        def pixels(left, right):
            return sum(ImageChops.difference(left, right).convert("L").histogram()[35:])

        def read(action):
            before = region()
            _click(*VERBS[action])
            time.sleep(.25)
            _click(*PANELS["status"][2])
            deadline = time.monotonic() + 14
            while pixels(before, current := region()) < 150:
                assert time.monotonic() < deadline, action
                time.sleep(.06)
            current.save(path / f"{action}.png")
            deadline = time.monotonic() + 12
            while pixels(before, region()) >= 30:
                assert time.monotonic() < deadline, f"clear {action}"
                time.sleep(.08)
            return current

        look, opened, closed = map(read, ("LookAt", "Open", "Close"))
        assert pixels(look, opened) > 150, "Explicit LookAt must not use the fallback"
        assert pixels(opened, closed) < 30, "Open and Close must use the same fallback"
        before_walk = region()
        _click(*PANELS["status"][2])
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            assert pixels(before_walk, region()) < 50, "An ordinary walk click ran the fallback"
            time.sleep(.06)
        return {"look_is_explicit": True, "open_and_close_share_fallback": True, "walk_unchanged": True,
                "linked_verb_table": ids}

    result = station(game, output / "action-witness", game / "project.json",
                     service_observer=observe, service_check_only=True)
    assert result["service_check_passed"]
    end = station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-fallback.json").write_text(json.dumps({
        **proof, **result["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    (browser if sys.argv[1] == "browser" else native)(Path(sys.argv[2]))
