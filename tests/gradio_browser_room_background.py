"""Real Chrome: import a room PNG, save the combined project and reopen it."""
from pathlib import Path
import json
import os
import re
import tempfile

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_service import add_decoration
from adventure_studio.studio_sequences import compose_story_project


def run(width, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as playwright:
        png = Path(directory) / "room.png"
        color = (18, 166, 111)
        Image.new("RGB", (width, 200), color).save(png)
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            report = page.locator("#native-project-report textarea, #native-project-report input")
            page.locator("#native-sync").click()
            expect(report).to_have_value(re.compile(r"Story-Räume übernommen"), timeout=30000)
            with page.expect_file_chooser() as chooser:
                page.locator("#native-background-file").click()
            chooser.value.set_files(str(png))
            if width > 640:
                page.locator("#native-background-expand input[type=checkbox]").check()
            page.locator("#native-background-add").click()
            expect(report).to_have_value(re.compile(r"Raumhintergrund für Harbor gespeichert"), timeout=30000)
            page.locator("#native-hotspot input").click()
            page.get_by_role("option", name="Door", exact=True).click()
            expect(page.locator("#native-exit-x input")).to_have_value("450", timeout=30000)
            expect(page.locator("#native-hotspot-size textarea, #native-hotspot-size input")).to_have_value(
                "16 × 16 Pixel", timeout=30000)
            hotspot_preview = page.locator("#native-hotspot-preview img").first
            expect(hotspot_preview).to_be_visible(timeout=30000)
            page.wait_for_function("""width => {
                const image = document.querySelector('#native-hotspot-preview img');
                return image && image.complete && image.naturalWidth === width && image.naturalHeight === 200;
            }""", arg=width, timeout=30000)
            hotspot_preview.scroll_into_view_if_needed()
            rect = hotspot_preview.evaluate("""img => {
                const r = img.getBoundingClientRect();
                const scale = Math.min(r.width / img.naturalWidth, r.height / img.naturalHeight);
                return {x: r.left + (r.width - img.naturalWidth * scale) / 2,
                        y: r.top + (r.height - img.naturalHeight * scale) / 2, scale};
            }""")
            page.mouse.click(rect["x"] + 480.5 * rect["scale"],
                             rect["y"] + 80.5 * rect["scale"])
            expect(page.locator("#native-exit-x input")).to_have_value("480", timeout=30000)
            expect(page.locator("#native-exit-y input")).to_have_value("80", timeout=30000)
            arrival_preview = page.locator("#native-arrival-preview img").first
            expect(page.locator("#native-arrival-target textarea, #native-arrival-target input")).to_have_value(
                re.compile(r"Cellar: Raumstart"), timeout=30000)
            expect(arrival_preview).to_be_visible(timeout=30000)
            page.wait_for_function("""() => {
                const image = document.querySelector('#native-arrival-preview img');
                return image && image.complete && image.naturalWidth === 640 && image.naturalHeight === 200;
            }""", timeout=30000)
            arrival_preview.scroll_into_view_if_needed()
            rect = arrival_preview.evaluate("""img => {
                const r = img.getBoundingClientRect();
                const scale = Math.min(r.width / img.naturalWidth, r.height / img.naturalHeight);
                return {x: r.left + (r.width - img.naturalWidth * scale) / 2,
                        y: r.top + (r.height - img.naturalHeight * scale) / 2, scale};
            }""")
            page.mouse.click(rect["x"] + 180.5 * rect["scale"],
                             rect["y"] + 112.5 * rect["scale"])
            expect(page.locator("#native-arrival-x input")).to_have_value("180", timeout=30000)
            expect(page.locator("#native-arrival-y input")).to_have_value("112", timeout=30000)
            page.locator("#native-exit-save").click()
            expect(report).to_have_value(re.compile(r"Raumausgang Door für Harbor gespeichert"), timeout=30000)
            page.locator("#studio-project-save").click()
            link = page.locator("#studio-project-download a[download]")
            expect(link.first).to_be_visible(timeout=30000)
            with page.expect_download() as downloading:
                link.first.click()
            saved = evidence / "adventure.studio.json"
            downloading.value.save_as(str(saved))
            _, raw = parse_studio_project(saved.read_text(encoding="utf-8"))
            room = parse_document(raw).rooms[0]
            assert room.authored_background and room.geometry.room_width == width
            assert set(room.pixels) == {room.palette.index(color)}
            door = next(h for h in room.hotspots if h.id == "Door")
            assert (door.x, door.y, door.authored_exit_position) == (480, 80, True)
            assert door.arrival_position == (180, 112)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.locator("#studio-project-file input[type=file]").set_input_files(str(saved))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(report).to_have_value(re.compile(r"Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=30000)
            page.locator("#native-sync").click()
            expect(report).to_have_value(re.compile(r"Story-Räume übernommen"), timeout=30000)
            preview = page.locator("#native-background-preview")
            preview.scroll_into_view_if_needed()
            expect(preview.locator("img").first).to_be_visible(timeout=30000)
            page.wait_for_function(
                """width => {
                    const img = document.querySelector('#native-background-preview img');
                    return img && img.naturalWidth === width && img.naturalHeight === 200;
                }""", arg=width, timeout=30000)
            page.locator("#studio-project-save").click()
            expect(link.first).to_be_visible(timeout=30000)
            with page.expect_download() as downloading:
                link.first.click()
            reopened = evidence / "reopened.studio.json"
            downloading.value.save_as(str(reopened))
            assert parse_studio_project(reopened.read_text(encoding="utf-8"))[1] == raw
            page.screenshot(path=str(evidence / "reopened.png"), full_page=True)
            # Exercise the Story-owned placement path without changing the
            # original background/exit fixture used by native tests.
            selection = page.locator("#native-hotspot input")
            if selection.input_value() != "Key":
                selection.click()
                page.get_by_role("option", name="Key", exact=True).click()
            expect(selection).to_have_value("Key", timeout=30000)
            key = next(h for h in room.hotspots if h.id == "Key")
            expect(page.locator("#native-exit-x input")).to_have_value(str(key.x), timeout=30000)
            expect(page.locator("#native-exit-y input")).to_have_value(str(key.y), timeout=30000)
            expect(hotspot_preview).to_be_visible(timeout=30000)
            hotspot_preview.scroll_into_view_if_needed()
            rect = hotspot_preview.evaluate("""img => {
                const r = img.getBoundingClientRect();
                const scale = Math.min(r.width / img.naturalWidth, r.height / img.naturalHeight);
                return {x: r.left + (r.width - img.naturalWidth * scale) / 2,
                        y: r.top + (r.height - img.naturalHeight * scale) / 2, scale};
            }""")
            page.mouse.click(rect["x"] + 270.5 * rect["scale"],
                             rect["y"] + 130.5 * rect["scale"])
            expect(page.locator("#native-exit-x input")).to_have_value("270", timeout=30000)
            expect(page.locator("#native-exit-y input")).to_have_value("130", timeout=30000)
            page.locator("#native-hotspot-save").click()
            expect(report).to_have_value("Story-Position prüfen, Änderung bestätigen und Story-Räume erneut übernehmen",
                                        timeout=30000)
            page.get_by_role("button", name="Geprüfte Änderung jetzt übernehmen", exact=True).click()
            # Confirmation is asynchronous; use the existing global report.
            expect(page.locator("#story-change-report textarea, #story-change-report input")).to_have_value(re.compile(r"ÜBERNOMMEN:"), timeout=30000)
            page.locator("#native-sync").click()
            expect(report).to_have_value(re.compile(r"Story-Räume übernommen"), timeout=30000)
            previous_href = link.first.get_attribute("href")
            page.locator("#studio-project-save").click()
            expect(link.first).not_to_have_attribute("href", previous_href, timeout=30000)
            with page.expect_download() as downloading:
                link.first.click()
            moved = evidence / "story-hotspot-position.studio.json"
            downloading.value.save_as(str(moved))
            from adventure_studio.studio_service import change_position
            old_story, _ = parse_studio_project(saved.read_text(encoding="utf-8"))
            moved_story, moved_native = parse_studio_project(moved.read_text(encoding="utf-8"))
            assert moved_story == change_position(old_story, "Key", 270, 130).story_json
            assert moved_native == compose_story_project(moved_story, raw)
            (evidence / "result.json").write_text(json.dumps({"real_chrome_background_roundtrip": True, "room_width": width,
                "visual_hotspot_exit_placement": True, "visual_story_hotspot_placement": True}), encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            raise
        finally:
            browser.close()


def run_connections(evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
    story = add_decoration(story, "Harbor", "Passage", "Passage", "A passage.").story_json
    fixture = evidence / "input.studio.json"
    fixture.write_text(canonical_studio_project(story, compose_story_project(story)), encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.locator("#studio-project-file input[type=file]").set_input_files(str(fixture))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            report = page.locator("#native-project-report textarea, #native-project-report input")
            expect(report).to_have_value(re.compile(r"Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=30000)
            page.locator("#native-hotspot input").click()
            page.get_by_role("option", name="Passage", exact=True).click()
            target = page.locator("#native-connection-target input")
            link = page.locator("#studio-project-download a[download]").first
            previous_href = None
            for name, destination in (("created", "Cellar"), ("retargeted", "Archive"), ("removed", None)):
                if destination:
                    target.click()
                    page.get_by_role("option", name=destination, exact=True).click()
                    page.locator("#native-connection-save").click()
                    expect(report).to_have_value(f"Raumverbindung Passage → {destination} gespeichert", timeout=30000)
                else:
                    page.locator("#native-connection-remove").click()
                    expect(report).to_have_value("Raumverbindung Passage entfernt", timeout=30000)
                page.locator("#studio-project-save").click()
                expect(link).to_be_visible(timeout=30000)
                if previous_href is not None:
                    expect(link).not_to_have_attribute("href", previous_href, timeout=30000)
                previous_href = link.get_attribute("href")
                with page.expect_download() as downloading:
                    link.click()
                saved = evidence / f"{name}.studio.json"
                downloading.value.save_as(str(saved))
                restored_story, raw = parse_studio_project(saved.read_text(encoding="utf-8"))
                passage = next(h for h in parse_document(raw).rooms[0].hotspots if h.id == "Passage")
                assert passage.exit_destination == destination
                assert passage.authored_exit_connection == (destination is not None)
                assert compose_story_project(restored_story, raw) == raw
            page.screenshot(path=str(evidence / "connections.png"), full_page=True)
            (evidence / "result.json").write_text(json.dumps({"real_chrome_free_connections": True}), encoding="utf-8")
        except Exception:
            page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            raise
        finally:
            browser.close()


def run_player(evidence):
    from adventure_studio.studio_actors import create_costume

    evidence.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
    png = evidence / "player.png"
    Image.new("RGBA", (16, 24), (220, 35, 190, 255)).save(png)
    raw = create_costume(compose_story_project(story), str(png), "PlayerArt", True)
    raw = create_costume(raw, str(png), "AlternateArt", True)
    fixture = evidence / "input.studio.json"
    fixture.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
            page.locator("#studio-project-file input[type=file]").set_input_files(str(fixture))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            report = page.locator("#native-project-report textarea, #native-project-report input")
            expect(report).to_have_value(re.compile(r"Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=30000)
            current = page.locator("#native-ego-current textarea, #native-ego-current input")
            link = page.locator("#studio-project-download a[download]").first
            previous_href = None
            for name in ("PlayerArt", "AlternateArt", None):
                if name is not None:
                    selector = page.locator("#native-costume-select input")
                    if selector.input_value() != name:
                        selector.click()
                        page.get_by_role("option", name=name, exact=True).click()
                    page.locator("#native-ego-save").click()
                else:
                    page.locator("#native-ego-reset").click()
                expect(current).to_have_value(name or "Standard", timeout=30000)
                page.locator("#studio-project-save").click()
                expect(link).to_be_visible(timeout=30000)
                if previous_href is not None:
                    expect(link).not_to_have_attribute("href", previous_href, timeout=30000)
                previous_href = link.get_attribute("href")
                with page.expect_download() as downloading:
                    link.click()
                saved = evidence / f"{name or 'default'}.studio.json"
                downloading.value.save_as(str(saved))
                restored_story, restored = parse_studio_project(saved.read_text())
                assert parse_document(restored).ego_costume == name
                assert compose_story_project(restored_story, restored) == restored
            page.screenshot(path=str(evidence / "player.png"), full_page=True)
            (evidence / "result.json").write_text(json.dumps({"real_chrome_player_costume": True}))
        except Exception:
            page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            raise
        finally:
            browser.close()


def run_handover(evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
    original = compose_story_project(story)
    fixture = evidence / "input.studio.json"
    fixture.write_text(canonical_studio_project(story, original))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        try:
            def load(path):
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded", timeout=30000)
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                    re.compile(r"Story, Actors, Costumes und Interaktionen gemeinsam geladen"), timeout=30000)

            def select_target():
                room = page.locator("#native-room input")
                if room.input_value() != "Cellar":
                    room.click()
                    page.get_by_role("option", name="Cellar", exact=True).click()
                page.locator("#native-hotspot input").click()
                page.get_by_role("option", name="Door2", exact=True).click()

            def save(name):
                page.locator("#studio-project-save").click()
                link = page.locator("#studio-project-download a[download]").first
                expect(link).to_be_visible(timeout=30000)
                with page.expect_download() as downloading:
                    link.click()
                path = evidence / name
                downloading.value.save_as(str(path))
                return path

            current = page.locator("#native-use-consumptions textarea, #native-use-consumptions input")
            load(fixture)
            expect(current).to_have_value("Keine", timeout=30000)
            select_target()
            page.locator("#native-use-consume").click()
            expect(current).to_have_value("Cellar: Badge → Door2", timeout=30000)
            saved = save("consuming.studio.json")
            restored_story, raw = parse_studio_project(saved.read_text())
            assert parse_document(raw).rooms[1].use_rules[0].consume_item
            assert compose_story_project(restored_story, raw) == raw
            load(saved)
            expect(current).to_have_value("Cellar: Badge → Door2", timeout=30000)
            page.locator("#native-sync").click()
            expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                re.compile(r"Story-Räume übernommen"), timeout=30000)
            expect(current).to_have_value("Cellar: Badge → Door2", timeout=30000)
            page.screenshot(path=str(evidence / "consuming.png"), full_page=True)
            select_target()
            page.locator("#native-use-keep").click()
            expect(current).to_have_value("Keine", timeout=30000)
            assert parse_studio_project(save("reset.studio.json").read_text())[1] == original
            (evidence / "result.json").write_text(json.dumps({"real_chrome_inventory_handover": True}))
        except Exception:
            page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    evidence = Path(os.environ.get("ADVENTURE_STUDIO_BACKGROUND_EVIDENCE",
                                  "/tmp/studio-background-evidence"))
    run(640, evidence)
    run(960, evidence / "extended")
    run_connections(evidence / "connections")
    run_player(evidence / "player")
    run_handover(evidence / "handover")
