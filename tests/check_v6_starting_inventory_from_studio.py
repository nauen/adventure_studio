"""Exercise starting inventory through real Studio and unchanged ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document, starting_inventory_choices
from adventure_studio.scumm_station_probe import observation, run as station
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from gradio_browser_v6_costume_preload import download

WANTED = ("Service::Relay", "Control::Tool")


def from_browser(evidence, output):
    output.mkdir(parents=True, exist_ok=True)
    file = output / "station.studio.json"
    with ZipFile(evidence) as archive:
        file.write_bytes(archive.read("layout.studio.json"))
        baseline = archive.read("game-430.zip")
    (output / "recorded-baseline.zip").write_bytes(baseline)
    story, raw = parse_studio_project(file.read_text())
    labels = {ref: title for title, ref in starting_inventory_choices(parse_document(raw))}
    downloads = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, upload in ((1440, file), (430, output / "with-items-1440.studio.json")):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            def tab(name):
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name=name, exact=True).click()
                else:
                    page.get_by_role("tab", name=name, exact=True).click()
                expect(page.get_by_role("tab", name=name, exact=True)).to_have_attribute("aria-selected", "true")

            def load_project(path):
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")

            def open_native_export():
                tab("Native Interaktionsabläufe")

            def save_game(name):
                path = output / f"{name}.zip"
                download(page, "native-game-export-button", "native-game-export-file", path)
                return path

            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                load_project(upload)
                tab("Gegenstände")
                choices = page.locator("#starting-inventory-items")
                btn = page.locator("#starting-inventory-save")
                status = page.locator("#starting-inventory-report")
                expect(btn).to_be_enabled()
                if width == 1440:
                    expect(status).to_contain_text("Gespeichertes Startinventar: leer.")
                    for ref in WANTED:
                        field = choices.locator("input").first
                        field.click()
                        field.fill(labels[ref].partition(" (")[0])
                        choices.get_by_role("option", name=labels[ref], exact=True).click()
                    btn.click()
                expect(status).to_contain_text("Gespeichertes Startinventar: " + ", ".join(labels[ref] for ref in WANTED))
                btn.scroll_into_view_if_needed()
                rect = btn.bounding_box()
                assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                saved = output / f"with-items-{width}.studio.json"
                download(page, "studio-project-save", "studio-project-download", saved)
                current_story, current = parse_studio_project(saved.read_text())
                original = parse_document(compose_story_project(story, raw))
                edited = parse_document(compose_story_project(current_story, current))
                assert current_story == story and edited.starting_inventory == WANTED
                from dataclasses import replace
                assert replace(edited, starting_inventory=()) == original
                open_native_export()
                downloads.append(save_game(f"starts-{width}"))
                if width == 430:
                    # Clear in the ordinary form, then verify both linked game files
                    # against the already accepted original (not just model defaults).
                    tab("Gegenstände")
                    for ref in WANTED:
                        tag = choices.get_by_text(labels[ref], exact=True)
                        tag.locator("..").get_by_role("button").click()
                    btn.click()
                    expect(status).to_contain_text("Gespeichertes Startinventar: leer.")
                    open_native_export()
                    cleared = save_game("cleared-430")
                    with ZipFile(cleared) as new, ZipFile(output / "recorded-baseline.zip") as old:
                        for name in ("tentacle.000", "tentacle.001"):
                            assert new.read(name) == old.read(name), name
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert downloads[0].read_bytes() == downloads[1].read_bytes()
    with ZipFile(downloads[1]) as archive:
        assert parse_document(archive.read("project.json").decode()).starting_inventory == WANTED
    (output / "starting-inventory-studio.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "empty_selection_same_linked_bytes": True, "zip_sha256": sha256(downloads[1].read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def from_native(output):
    game = output / "authored-game"
    game.mkdir(exist_ok=True)
    with ZipFile(output / "starts-430.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(archive.read(name))

    def observe(native, process):
        assert process.poll() is None
        first = observation(native, "control")
        later = observation(native, "service-ready")
        for frame in (first, later):
            assert frame["inventory"]["relay"] >= 40 and frame["inventory"]["tool"] >= 40, frame
            assert frame["inventory"]["coolant"] < 10, frame
        assert first["pickups"]["tool"] < 10 and later["pickups"]["relay"] < 10, (first, later)
        return {"first_room": first["inventory"], "after_room_change": later["inventory"],
                "not_available_from_original_rooms": True}

    proof = station(game, output / "native", game / "project.json", service_observer=observe, service_check_only=True)
    assert proof["service_check_passed"]
    (output / "starting-inventory-native.json").write_text(json.dumps({
        "passed": True, "evidence": proof["service_observation"],
        "linked": {name: sha256((game / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--native":
        from_native(Path(sys.argv[2]))
    else:
        from_browser(Path(sys.argv[1]), Path(sys.argv[2]))
