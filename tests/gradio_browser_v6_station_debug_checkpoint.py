"""Author and reopen a real game trace marker in the ordinary editor."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND, RoomNoticeStep
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from tempfile import TemporaryDirectory
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_station_v6_costume_preload import LINKED
ROOM = "Service"
MEASUREMENT = ("StatusPanel", "Pull")
MARKER = 'RELAIS PRUEFUNG 100% "OK"'
STEP = RoomNoticeStep(MARKER, presentation="debug")


def make_fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", "Spielvariable setzen",
                               None, None, "var:CheckpointControl", 1)
    return canonical_studio_project(story, raw)


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "station-existing.studio.json"
    saved, game = output / "station-debug-checkpoint.studio.json", output / "adventure.zip"
    panel, verb = MEASUREMENT
    expected_text = re.escape(MARKER)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            open_project(page, path, mobile)

        def field(id_):
            return page.locator(f"#{id_} input, #{id_} textarea").first

        def choose_sequence(verb):
            select(page, "native-condition-sequence", f"{ROOM} / {panel} / {verb} [sonst/immer]")
            ctrl = field("native-condition-sequence")
            ctrl.focus()
            ctrl.press("Tab")
            expect(field("native-condition-selection")).to_have_value(f"{ROOM} / {panel} / {verb}")
            expect(field("native-action-step-selection")).to_have_value(f"{ROOM} / {panel} / {verb} / Schritt 1")

        def verify_form():
            expect(field("native-action-kind")).to_have_value(DEBUG_CHECKPOINT_KIND)
            expect(field("native-notice-text")).to_have_accessible_name("Text im Testprotokoll")
            expect(field("native-notice-text")).to_have_value(MARKER)
            expect(field("native-notice-x")).to_be_hidden()
            expect(field("native-notice-y")).to_be_hidden()

        try:
            if not mobile:
                original.write_text(make_fixture(), encoding="utf-8")
                load(original)
                choose_sequence("Close")
                select(page, "native-hotspot", panel)
                select(page, "native-action-verb", verb)
                select(page, "native-action-kind", DEBUG_CHECKPOINT_KIND)
                marker = field("native-notice-text")
                expect(marker).to_have_accessible_name("Text im Testprotokoll")
                marker.fill(MARKER)
                marker.press("Tab")
                verify_form()
                page.locator("#native-action-add").click()
                expect(field("native-action-steps")).to_have_value(re.compile(expected_text))
                download(page, "studio-project-save", "studio-project-download", saved)
                before_story, before = parse_studio_project(original.read_text())
                after_story, after = parse_studio_project(saved.read_text())
                original_doc, saved_doc = map(parse_document, (before, after))
                assert after_story == before_story
                assert replace(saved_doc, interaction_sequences=original_doc.interaction_sequences) == original_doc
                assert all(seq in saved_doc.interaction_sequences for seq in original_doc.interaction_sequences)
                extra, = [seq for seq in saved_doc.interaction_sequences if seq not in original_doc.interaction_sequences]
                assert (extra.room, extra.hotspot_id, extra.verb, extra.steps) == (ROOM, panel, verb, (STEP,))
                load(saved)
            else:
                load(from_desktop / saved.name)
            choose_sequence("Close")
            choose_sequence(verb)
            verify_form()
            expect(field("native-action-steps")).to_have_value(re.compile(expected_text))
            if mobile:
                download(page, "studio-project-save", "studio-project-download", saved)
            download(page, "native-game-export-button", "native-game-export-file", game)
            if mobile:
                assert saved.read_bytes() == (from_desktop / saved.name).read_bytes()
                assert game.read_bytes() == (from_desktop / game.name).read_bytes()
            with ZipFile(game) as linked:
                doc = parse_document(linked.read("project.json").decode())
                measurement, = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, panel, verb)]
                assert measurement.steps == (STEP,)
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
            (output / "browser-v6-station-debug-checkpoint.json").write_text(json.dumps({
                "project_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "station-debug-checkpoint-browser-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
