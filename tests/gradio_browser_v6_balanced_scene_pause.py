"""Author the pause with regular Studio scene controls, save, reopen, export."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_sequence_step, compose_story_project, edit_room_cue_action,
    save_room_cue, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select

ROOM, PANEL = "Service", "StatusPanel"
FLAGS = {"Open", "Pull"}
RUNNING, PAUSED, RELEASED = "#28afeb", "#2ec99e", "#f0d23d"
ORDINARY, FINISHED = "#50697d", "#f56923"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Schaltfrist")
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=4)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Raumfarbe setzen",
                               amount=10, subtitle=FINISHED)

    def append(verb, kind, amount=None, color=None, target=None):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None, target, amount,
                                   subtitle=color)
    append("Close", "Raumfarbe setzen", 10, ORDINARY)
    append("Close", "Raumfarbe setzen", 9, RUNNING)
    append("Close", ROOM_CUE_START, target=cue)
    for verb in sorted(FLAGS):
        append(verb, "Raumfarbe setzen", 9, PAUSED)
        append(verb, "Warten", 7)
        append(verb, "Raumfarbe setzen", 9, RELEASED)
    return story, set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    before = parse_document(raw)
    expected = replace(before, interaction_sequences=tuple(
        replace(seq, pause_background=True)
        if (seq.room, seq.hotspot_id) == (ROOM, PANEL) and seq.verb in FLAGS else seq
        for seq in before.interaction_sequences))
    seed, saved, game = (output / name for name in
                         ("station-existing.studio.json","station-pause.studio.json","adventure.zip"))
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def load(source, mobile):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width":430 if mobile else 1440,"height":900},
                                    accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com","fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            open_project(page, source, mobile)

        def choose(verb):
            select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
            expect(page.locator("#native-condition-selection :is(input,textarea)").first).to_have_value(
                f"{ROOM} / {PANEL} / {verb}")
            expect(page.locator("#native-scene-input-save")).to_be_enabled()
            return page.locator("#native-scene-pause-background input[type=checkbox]")

        try:
            load(seed, False)
            for verb in sorted(FLAGS):
                check = choose(verb)
                expect(check).not_to_be_checked()
                check.check()
                page.locator("#native-scene-input-save").click()
                expect(page.locator("#native-project-report :is(input,textarea)").first).to_have_value(
                    "Szenenbedienung gespeichert: Eingaben gesperrt, Zeiger sichtbar, Hintergrundabläufe pausieren")
            expect(choose("Close")).not_to_be_checked()
            download(page, "studio-project-save", "studio-project-download", saved)
            same_story, actual = parse_studio_project(saved.read_text())
            assert same_story==story and parse_document(actual)==expected
            load(saved, True)
            for verb in sorted(FLAGS):
                expect(choose(verb)).to_be_checked()
            expect(choose("Close")).not_to_be_checked()
            download(page, "native-game-export-button", "native-game-export-file", game)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output/"browser-failure.png"),timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(game) as linked:
        assert parse_document(linked.read("project.json").decode())==parse_document(compose_story_project(story,actual))
        hashes={name:sha256(linked.read(name)).hexdigest() for name in ("tentacle.000","tentacle.001")}
    (output/"chrome-pause.json").write_text(json.dumps({
        "passed":True,"fresh_reopen_width":430,"saved_sha256":sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256":sha256(game.read_bytes()).hexdigest(),"linked_sha256":hashes
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]))
