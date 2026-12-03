"""Author and reopen the same Lighthouse room through the common visual workspace."""
import json
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_lighthouse import EXAMPLE, author_project
from gradio_browser_lighthouse import click_image_pixel, visible_preview, await_walkbox_selection


def run(evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    assets = evidence / "assets"
    original = evidence / "lighthouse-original.studio.json"
    original.write_text(author_project(EXAMPLE.read_text(encoding="utf-8"), assets), encoding="utf-8")
    initial_story, initial_native = parse_studio_project(original.read_text(encoding="utf-8"))
    before = {room.name: room for room in parse_document(initial_native).rooms}
    marker = (39, 197, 173)
    with Image.open(assets / "workshop.png") as original_background:
        changed = original_background.copy()
    ImageDraw.Draw(changed).rectangle((48, 77, 64, 96), fill=marker)
    background = evidence / "workshop-edited.png"
    changed.save(background)
    report = {"passed": False, "steps": []}

    def assert_project(path):
        story, native = parse_studio_project(path.read_text(encoding="utf-8"))
        assert story == initial_story
        rooms = {room.name: room for room in parse_document(native).rooms}
        workshop = rooms["Workshop"]
        box, = workshop.walkboxes
        assert box.corners == ((40, 80), (296, 80), (296, 145), (40, 145))
        assert workshop.palette[workshop.pixels[85 * 320 + 57]] == marker
        hotspots = {h.id: h for h in workshop.hotspots}
        assert (hotspots["DoorLocalRestorePower"].x, hotspots["DoorLocalRestorePower"].y) == (48, 100)
        assert hotspots["Back2"].exit_destination == "Harbor"
        assert workshop.use_rules == before["Workshop"].use_rules
        door = next(h for h in rooms["Harbor"].hotspots if h.id == "Door")
        assert (door.exit_destination, door.arrival_position) == ("Workshop", (108, 120))
        assert rooms["MachineRoom"] == before["MachineRoom"]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        status = page.locator("#native-project-report textarea, #native-project-report input")
        canvas = page.locator("#native-workspace-image img").first
        context = page.locator("#native-workspace-context textarea, #native-workspace-context input")

        def select(control, label):
            field = page.locator(f"#{control} input")
            if field.input_value() != label:
                field.click()
                page.locator(f"#{control}").get_by_role("option", name=label, exact=True).click()
            expect(field).to_have_value(label, timeout=30000)

        def mode(label, shown):
            old = canvas.get_attribute("src") if canvas.count() else None
            page.locator("#native-workspace-mode").get_by_role("radio", name=label, exact=True).check()
            expect(context).to_have_value(shown, timeout=30000)
            image = visible_preview(page, "native-workspace-image")
            if old:
                expect(image).not_to_have_attribute("src", old, timeout=30000)
            return image

        def load(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            page.get_by_role("tab", name="Native Interaktionsabläufe").click()
            expect(status).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),
                                         timeout=60000)
            page.locator("#native-sync").click()
            expect(status).to_have_value(re.compile("Story-Räume übernommen"), timeout=60000)

        def save(path):
            page.locator("#studio-project-save").click()
            link = page.locator("#studio-project-download a[download]").first
            expect(link).to_be_visible(timeout=60000)
            with page.expect_download(timeout=60000) as downloaded:
                link.click()
            downloaded.value.save_as(str(path))
            assert_project(path)

        try:
            load(original)
            select("native-room", "Workshop")
            expect(context).to_have_value("Workshop", timeout=30000)
            page.locator("#native-background-file input[type=file]").set_input_files(str(background))
            page.locator("#native-background-add").click()
            expect(status).to_have_value(re.compile("Raumhintergrund für Workshop gespeichert"), timeout=30000)
            report["steps"].append("background")

            select("native-hotspot", "DoorLocalRestorePower")
            xfield, yfield = (page.locator(f"#native-exit-{axis} input") for axis in ("x", "y"))
            expect(xfield).to_have_value("24", timeout=30000)
            image = mode("Hotspots", "Workshop")
            click_image_pixel(page, image, 48, 100)
            expect(xfield).to_have_value("48", timeout=30000)
            expect(yfield).to_have_value("100", timeout=30000)
            page.locator("#native-hotspot-save").click()
            expect(status).to_have_value("Hotspot DoorLocalRestorePower für Workshop gespeichert", timeout=30000)
            report["steps"].append("hotspot")

            image = mode("Laufwege", "Workshop")
            await_walkbox_selection(page, "Workshop", 1)
            for corner, y in ((1, 80), (4, 145)):
                select("native-walkbox-corner", f"Eckpunkt {corner} verschieben")
                click_image_pixel(page, image, 40, y)
                expect(page.locator("#native-walkbox-corners textarea, #native-walkbox-corners input")).to_have_value(
                    re.compile(rf"40,{y}"), timeout=30000)
            page.locator("#native-walkbox-add").click()
            expect(status).to_have_value(re.compile("Walkbox 1 für Workshop gespeichert"), timeout=30000)
            expect(page.locator("#native-room input")).to_have_value("Workshop")
            report["steps"].append("walkable-area")

            select("native-room", "Harbor")
            select("native-hotspot", "Door")
            expect(page.locator("#native-arrival-target textarea, #native-arrival-target input")).to_have_value("Workshop: Ankunft 60,100", timeout=30000)
            image = mode("Zielankunft", "Harbor → Workshop (Zielankunft)")
            click_image_pixel(page, image, 108, 120)
            expect(page.locator("#native-arrival-x input")).to_have_value("108", timeout=30000)
            expect(page.locator("#native-arrival-y input")).to_have_value("120", timeout=30000)
            page.locator("#native-exit-save").click()
            expect(status).to_have_value("Raumausgang Door für Harbor gespeichert", timeout=30000)
            expect(page.locator("#native-room input")).to_have_value("Harbor")
            report["steps"].append("arrival")

            edited = evidence / "lighthouse-workspace.studio.json"
            save(edited)
            load(edited)
            select("native-room", "Workshop")
            select("native-hotspot", "DoorLocalRestorePower")
            expect(context).to_have_value("Workshop", timeout=30000)
            expect(xfield).to_have_value("48", timeout=30000)
            expect(yfield).to_have_value("100", timeout=30000)
            save(evidence / "lighthouse-workspace-reopened.studio.json")
            page.locator("#native-room-workspace").screenshot(path=str(evidence / "workshop.png"))
            report.update(passed=True, reopened=True)
        finally:
            (evidence / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if not report["passed"]:
                page.screenshot(path=str(evidence / "failure.png"), full_page=True)
            browser.close()


if __name__ == "__main__":
    run(Path(os.environ["ADVENTURE_STUDIO_ROOM_WORKSPACE_EVIDENCE"]))
