"""Author a cabinet whose switch is available only in the open state."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.story import Item, Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, author_object_parent, compose_story_project,
    import_object_base_image, import_object_open_image,
)
from examples.build_station import EXAMPLE, author_project

ROOM = "Service"
COVER, CHILD = "CabinetCover", "BehindCabinet"
COVER_C1, COVER_C2, CHILD_COLOR = (240, 175, 95), (160, 230, 55), (225, 80, 180)


def cabinet_project():
    with TemporaryDirectory() as work:
        work = Path(work)
        story = parse_story_document(EXAMPLE.read_text())
        story = replace(story, items=(*story.items,
                        Item(COVER, "Abdeckung", "Schrankabdeckung.", ROOM, role="decoration"),
                        Item(CHILD, "Schalter", "Schalter im Schrank.", ROOM, role="decoration")),
                        placements=(*story.placements, Placement(COVER, 208, 72), Placement(CHILD, 240, 72)))
        story_raw, raw = parse_studio_project(author_project(canonical_story_json(story), work))
        for index, (obj, color, importer) in enumerate((
            (COVER, COVER_C1, import_object_base_image),
            (COVER, COVER_C2, import_object_open_image),
            (CHILD, CHILD_COLOR, import_object_base_image),
        )):
            file = work / f"cabinet-{index}.png"
            Image.new("RGB", (16, 16), color).save(file)
            raw = importer(raw, ROOM, obj, str(file))
        return story_raw, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, archive = (output / name for name in
                              ("station-existing.studio.json", "station-cabinet.studio.json", "adventure.zip"))
    story, initial = cabinet_project()
    source.write_text(canonical_studio_project(story, initial))
    expected = author_object_parent(initial, ROOM, CHILD, COVER, 2)
    for verb, state in (("Open", 2), ("Close", 1)):
        expected = append_sequence_step(expected, ROOM, "StatusPanel", verb, "Objektzustand setzen",
                                        None, None, COVER, state)
    expected = append_sequence_step(expected, ROOM, CHILD, "LookAt", "Raummeldung anzeigen",
                                    None, None, None, None, 120, 38, subtitle="INNER SWITCH")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def choose(id, label):
            dom = page.locator(f"#{id}")
            box = dom.get_by_role("combobox")
            if box.input_value() != label:
                box.click()
                dom.get_by_role("option", name=label, exact=True).click()
            expect(box).to_have_value(label)

        def fill(id, value):
            box = field(id)
            expect(box).to_be_visible()
            box.fill(str(value))
            box.press("Tab")
            expect(box).to_have_value(str(value))

        def load(path, viewport):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport=viewport, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            if tab.is_visible():
                tab.click()
            else:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            expect(field("native-project-report")).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            choose("native-room", ROOM)
            choose("native-hotspot", CHILD)
            target = field("object-visibility-parent")
            if not target.is_visible():
                page.locator("#native-room-workspace button.label-wrap").first.click()
            expect(target).to_be_enabled()

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            reuse = os.environ.get("CABINET_AUTHORED_STUDIO")
            if reuse:
                content = Path(reuse).read_bytes()
                assert sha256(content).hexdigest() == os.environ["CABINET_AUTHORED_STUDIO_SHA256"]
                saved.write_bytes(content)
            else:
                load(source, {"width": 1440, "height": 900})
                choose("object-visibility-parent", "Abdeckung")
                choose("object-visibility-state", "2")
                page.locator("#object-visibility-save").click()
                expect(field("native-project-report")).to_have_value("Objektsichtbarkeit gespeichert.")
                page.locator("#native-room-workspace button.label-wrap.open").first.click()
                expect(field("object-visibility-parent")).to_be_hidden()
                choose("native-hotspot", "StatusPanel")
                for verb, state in (("Open", 2), ("Close", 1)):
                    choose("native-action-verb", verb)
                    choose("native-action-kind", "Objektzustand setzen")
                    choose("native-action-target", f"Objekt: {COVER}")
                    fill("native-action-amount", state)
                    expect(field("native-action-verb")).to_have_value(verb)
                    page.locator("#native-action-add").click()
                    expect(field("native-condition-selection")).to_have_value(f"{ROOM} / StatusPanel / {verb}")
                    expect(field("native-action-steps")).to_have_value(re.compile(f"{COVER}: Zustand {state}"))
                choose("native-hotspot", CHILD)
                choose("native-action-verb", "LookAt")
                choose("native-action-kind", "Raummeldung anzeigen")
                fill("native-notice-text", "INNER SWITCH")
                fill("native-notice-x", 120)
                fill("native-notice-y", 38)
                page.locator("#native-action-add").click()
                expect(field("native-action-steps")).to_have_value(re.compile("INNER SWITCH"))
                download("studio-project-save", "studio-project-download", saved)
            saved_story, stored = parse_studio_project(saved.read_text())
            assert saved_story == story and parse_document(stored) == parse_document(expected)

            for width, height in ((390, 844), (1440, 900)):
                load(saved, {"width": width, "height": height})
                expect(field("object-visibility-parent")).to_have_value("Abdeckung")
                expect(field("object-visibility-state")).to_have_value("2")
                save = page.locator("#object-visibility-save")
                save.scroll_into_view_if_needed()
                expect(save).to_be_enabled()
                assert save.bounding_box()["height"] >= (44 if width == 390 else 24)
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-object-visibility.json").write_text(json.dumps({
                "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
