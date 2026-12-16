"""Open a real classic costume with an external palette in the ordinary Studio."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from test_scumm_costume_view import COST, PALS


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    marks = []
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        base = Path(work)
        costume, palette = base / "station-technician.cost", base / "station.pals"
        costume.write_bytes(COST)
        palette.write_bytes(PALS)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            for viewport in ({"width": 390, "height": 844}, {"width": 1440, "height": 900}):
                page = browser.new_page(viewport=viewport)
                page.set_default_timeout(30000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                expect(page.get_by_role("tablist").first).to_be_visible()
                if viewport["width"] == 390:
                    more = page.get_by_role("button", name="More tabs", exact=True)
                    expect(more).to_be_visible()
                    more.click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
                page.locator("#native-costume-view-source input[type=file]").set_input_files(str(costume))
                picture = page.locator("#native-costume-view-picture input").first
                expect(picture).to_have_value("Ebene 0 · Bild 0")
                page.locator("#native-costume-view-palette input[type=file]").set_input_files(str(palette))
                expect(page.locator("#native-costume-view-status textarea")).to_have_value(
                    "24 × 32 Pixel · Anker (-12, -31)")
                viewport_image = page.locator("#native-costume-view-image")
                viewport_image.scroll_into_view_if_needed()
                img = viewport_image.locator("img").first
                expect(img).to_be_visible()
                rendered = output / f"preview-{viewport['width']}.png"
                response = page.request.get(img.evaluate("(image) => image.src"))
                assert response.ok
                rendered.write_bytes(response.body())
                with Image.open(rendered) as outcome:
                    assert outcome.size == (24, 32)
                    assert sha256(outcome.convert("RGBA").tobytes()).hexdigest() == (
                        "ada9e60ecaac6a24e7d12562ae8baa5212231251f70d8b7fdb453b89dff53179")
                page.screenshot(path=str(output / f"studio-{viewport['width']}.png"))
                marks.append({"viewport": viewport, "png_sha256": sha256(rendered.read_bytes()).hexdigest()})
                page.close()
            assert costume.read_bytes() == COST and palette.read_bytes() == PALS
            (output / "native-costume-view-browser.json").write_text(json.dumps({
                "passed": True, "cost_sha256": sha256(COST).hexdigest(),
                "pals_sha256": sha256(PALS).hexdigest(), "marks": marks,
            }, indent=2) + "\n")
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
