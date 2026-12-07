"""Isolate stale movement fields after switching from a palette action."""
import json
from pathlib import Path
import re
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

from examples.build_station import EXAMPLE, author_project


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with tempfile.TemporaryDirectory() as work:
        source.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(12000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())

        def field(id):
            return page.locator(f"#{id} input, #{id} textarea").first

        def select(id, label):
            box = field(id)
            if box.input_value() != label:
                box.click()
                popup = page.get_by_role("option", name=label, exact=True)
                option = popup.or_(page.get_by_text(label, exact=True).and_(
                    page.locator("li, [role=option], [role=menuitem]")))
                option.filter(visible=True).click()
            expect(box).to_have_value(label)

        def fill(id, value):
            box = field(id)
            expect(box).to_be_visible(timeout=5000)
            box.fill(str(value))
            box.press("Tab")
            expect(box).to_have_value(str(value))

        started = []
        try:
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
            expect(field("native-project-report")).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select("native-room", "Service")
            for number in range(3):
                started.append(number)
                select("native-hotspot", "Door2")
                select("native-action-verb", "LookAt")
                select("native-action-kind", "Raumfarbe setzen")
                expect(field("native-action-amount")).to_have_accessible_name("Palettenplatz (0–255)")
                expect(field("native-action-x")).to_be_hidden()
                fill("native-action-amount", 12)
                fill("native-action-subtitle", "#737983")
                page.locator("#native-action-add").click()
                expect(field("native-action-steps")).to_have_value(re.compile("Raumfarbe: Platz 12 → #737983"))
                select("native-hotspot", "Robot")
                select("native-action-kind", "Actor versetzen")
                select("native-action-actor", "SpeakerTechnician")
                fill("native-action-x", 32 + number)
                fill("native-action-y", 85)
                page.locator("#native-action-add").click()
                expect(field("native-action-steps")).to_have_value(
                    re.compile(rf"SpeakerTechnician: zu \({32+number}, 85\) setzen"))
            (output / "action-switch.json").write_text(json.dumps({"passed": True, "iterations": len(started)}))
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            (output / "action-switch.json").write_text(json.dumps({
                "passed": False, "started": started,
                "menus": page.locator("[role=listbox], [role=option], li").filter(visible=True).all_text_contents()[:40],
                "hotspot_aria": page.locator("#native-hotspot").aria_snapshot()[:2500],
            }))
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
