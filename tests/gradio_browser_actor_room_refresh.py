"""Switch between an actor's room and a room without actors in the ordinary editor."""
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright


def run(source, log):
    expect.set_options(timeout=90000)
    with sync_playwright() as pw:
        local = os.environ.get("CHROME_EXECUTABLE")
        options = {"executable_path": local} if local else {"channel": "chrome"}
        browser = pw.chromium.launch(**options, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
            page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe")
            tab.click(timeout=90000, no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")

            def field(control):
                return page.locator(f"#{control} input").first

            def choose(control, value):
                box = field(control)
                if box.input_value() != value:
                    box.click(timeout=90000, no_wait_after=True)
                    page.locator(f"#{control}").get_by_role("option", name=value, exact=True).click(
                        timeout=90000, no_wait_after=True)
                expect(box).to_have_value(value)

            expect(field("native-room")).to_have_value("Harbor")
            actor = field("native-action-actor")
            expect(actor).to_have_value("SpeakerHarborMaster")
            choose("native-room", "Workshop")
            expect(field("native-hotspot")).to_have_value("Back2")
            expect(actor).to_have_value("")
            choose("native-hotspot", "Wire")
            choose("native-room", "Harbor")
            expect(actor).to_have_value("SpeakerHarborMaster")
            expect(page.get_by_text("Error", exact=True)).to_have_count(0)
            assert "SpeakerHarborMaster is not in the list of choices" not in log.read_text()
        except Exception:
            page.screenshot(path=str(log.with_name("room-refresh-last.png")), timeout=20000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
