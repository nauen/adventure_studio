"""Use the regular Station editor to set each scene option independently."""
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
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_station_v6_costume_preload import LINKED

ROOM, PANEL = "Service", "StatusPanel"
FLAGS = {"Pull": (True, False), "Close": (False, True)}
FROZEN, READY, ACTED = "#30faf0", "#fab822", "#66f459"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, actions in {
        "Pull": (("Raumfarbe setzen", 12, FROZEN, None), ("Warten", 7, None, None),
                 ("Raumfarbe setzen", 12, READY, None)),
        "Close": (("Raumfarbe setzen", 12, ACTED, None), ("Warten", 3, None, None),
                  ("Raum wechseln", None, None, "Control")),
    }.items():
        for kind, amount, rgb, target in actions:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None, target, amount,
                                       subtitle=rgb)
    raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
    return story, raw


def run(output, from_desktop=None):
    mobile = from_desktop is not None
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    saved, game = output / "station-scene-input.studio.json", output / "adventure.zip"
    story, raw = fixture()
    before = parse_document(raw)
    expected = replace(before, interaction_sequences=tuple(
        replace(seq, block_input=FLAGS[seq.verb][0], hide_cursor=FLAGS[seq.verb][1])
        if (seq.room, seq.hotspot_id) == (ROOM, PANEL) and seq.verb in FLAGS else seq
        for seq in before.interaction_sequences))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900},
                                    accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            open_project(page, path, mobile)

        def controls():
            return (page.locator("#native-scene-block-input input[type=checkbox]"),
                    page.locator("#native-scene-hide-cursor input[type=checkbox]"))

        def choose(verb):
            select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
            field = page.locator("#native-condition-selection input, #native-condition-selection textarea")
            expect(field).to_have_value(f"{ROOM} / {PANEL} / {verb}")
            expect(page.locator("#native-scene-input-save")).to_be_enabled()

        def verify(flags):
            for checkbox, checked in zip(controls(), flags):
                expect(checkbox).to_be_checked(checked=checked)

        try:
            if not mobile:
                source.write_text(canonical_studio_project(story, raw), encoding="utf-8")
                load(source)
                status = page.locator("#native-project-report textarea, #native-project-report input")
                for verb, flags in FLAGS.items():
                    choose(verb)
                    verify((False, False))
                    for checkbox, checked in zip(controls(), flags):
                        if checked:
                            checkbox.check()
                    page.locator("#native-scene-input-save").click()
                    desc = "Eingaben gesperrt, Zeiger sichtbar" if flags[0] else "Eingaben möglich, Zeiger ausgeblendet"
                    expect(status).to_have_value("Szenenbedienung gespeichert: " + desc)
                download(page, "studio-project-save", "studio-project-download", saved)
                load(saved)
            else:
                load(from_desktop / saved.name)
            for verb, flags in FLAGS.items():
                choose(verb)
                verify(flags)
            if mobile:
                download(page, "studio-project-save", "studio-project-download", saved)
            loaded_story, loaded_raw = parse_studio_project(saved.read_text())
            assert loaded_story == story and parse_document(loaded_raw) == expected
            download(page, "native-game-export-button", "native-game-export-file", game)
            if mobile:
                assert saved.read_bytes() == (from_desktop / saved.name).read_bytes()
                assert game.read_bytes() == (from_desktop / game.name).read_bytes()
            with ZipFile(game) as linked:
                linked_project = parse_document(linked.read("project.json").decode())
                found = {seq.verb: (seq.block_input, seq.hide_cursor) for seq in linked_project.interaction_sequences
                         if (seq.room, seq.hotspot_id) == (ROOM, PANEL) and seq.verb in FLAGS}
                assert found == FLAGS
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
            (output / "browser-v6-scene-input.json").write_text(json.dumps({
                "project_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "station-scene-input-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
