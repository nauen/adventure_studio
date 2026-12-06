"""Add a layer in the ordinary animation editor and reopen the same project."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import add_costume_layer, set_costume_animation
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE, author_project

COSTUME = "StationPilotCostume"
LAYER = "SignalArm"


def run(output, *, gallery=False):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, archive = (output / name for name in
                              ("station-existing.studio.json", "station-costume-layers.studio.json", "adventure.zip"))
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    story, initial = parse_studio_project(source.read_text())
    expected = add_costume_layer(initial, COSTUME, LAYER, "body")
    expected = set_costume_animation(expected, COSTUME, "walk", 8, "E", "Signal,Stride", True, LAYER)
    for direction in ("E", "W"):
        expected = set_costume_animation(expected, COSTUME, "stand", 12, direction, "", False, LAYER)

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

        def load(path, width):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(30000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            if width == 390:
                page.get_by_role("button", name="More tabs", exact=True).click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            else:
                page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            choose("native-costume-select", COSTUME)

        def download(button, box, path):
            page.locator(f"#{button}").click()
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            with page.expect_download() as downloaded:
                link.click()
            downloaded.value.save_as(str(path))

        try:
            load(source, 1440)
            fill("native-layer-name", LAYER)
            choose("native-layer-before", "Vor Körper")
            page.locator("#native-layer-add").click()
            expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            fill("native-animation-name", "walk")
            fill("native-animation-index", "8")
            choose("native-animation-direction", "E")
            choose("native-animation-layer", LAYER)
            expect(field("native-animation-commands")).to_have_value("")
            fill("native-animation-commands", "Signal,Stride")
            page.locator("#native-animation-loop input").check()
            page.locator("#native-animation-save").click()
            expect(field("native-project-report")).to_have_value(f"Kostümebene {LAYER}: walk / E gespeichert.")
            if gallery:
                choose("native-timeline-animation", "walk")
                expect(field("native-timeline-step")).to_have_value("1. Signal")
                cards = page.locator("#native-timeline-gallery img")
                expect(cards).to_have_count(2)
                cards.nth(1).click()
                expect(field("native-timeline-step")).to_have_value("2. Stride")
                page.locator("#native-timeline-left").click()
                expect(field("native-project-report")).to_have_value("Schritt nach links verschoben.", timeout=15000)
                expect(field("native-animation-commands")).to_have_value("Stride, Signal")
                expect(field("native-timeline-step")).to_have_value("1. Stride")
                choose("native-timeline-command", "NOP")
                page.locator("#native-timeline-append").click()
                expect(field("native-project-report")).to_have_value("Schritt angehängt.", timeout=15000)
                expect(field("native-animation-commands")).to_have_value("Stride, Signal, NOP")
                choose("native-timeline-step", "3. NOP")
                page.locator("#native-timeline-remove").click()
                expect(field("native-project-report")).to_have_value("Schritt entfernt.", timeout=15000)
                expect(field("native-animation-commands")).to_have_value("Stride, Signal")
                expected = set_costume_animation(expected, COSTUME, "walk", 8, "E", "Stride,Signal", True, LAYER)
            # Clear both the stand following the outward walk and the final west-facing stand.
            fill("native-animation-name", "stand")
            fill("native-animation-index", "12")
            for direction in ("E", "W"):
                choose("native-animation-direction", direction)
                expect(field("native-animation-commands")).to_have_value("")
                expect(page.locator("#native-animation-loop input")).not_to_be_checked()
                page.locator("#native-animation-save").click()
                expect(field("native-project-report")).to_have_value(f"Kostümebene {LAYER}: stand / {direction} geleert.")
            download("studio-project-save", "studio-project-download", saved)
            saved_story, stored = parse_studio_project(saved.read_text())
            assert saved_story == story and parse_document(stored) == parse_document(expected)

            for width in (390, 1440):
                load(saved, width)
                fill("native-animation-name", "walk")
                choose("native-animation-direction", "E")
                choose("native-animation-layer", LAYER)
                expect(field("native-animation-commands")).to_have_value(
                    "Stride, Signal" if gallery else "Signal, Stride")
                if gallery:
                    choose("native-timeline-animation", "walk")
                    expect(field("native-timeline-step")).to_have_value("1. Stride")
                expect(page.locator("#native-animation-loop input")).to_be_checked()
                add = page.locator("#native-layer-add")
                add.scroll_into_view_if_needed()
                assert add.bounding_box()["height"] >= (44 if width == 390 else 24)
            download("native-game-export-button", "native-game-export-file", archive)
            with ZipFile(archive) as linked:
                assert parse_document(linked.read("project.json").decode()) == parse_document(
                    compose_story_project(story, expected))
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-costume-layers.json").write_text(json.dumps({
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
    run(Path(sys.argv[1]), gallery="--gallery" in sys.argv[2:])
