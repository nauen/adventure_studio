"""Verify retained native costume layers in the real Studio, not a component fixture."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import _indexed_bmp
from test_scumm_costume_pose_session import COST

CYAN = (62, 208, 220, 255)
ORANGE = (253, 115, 18, 255)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    records = []
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        base = Path(work)
        costume, palette = base / "two-layer.cost", base / "room.bmp"
        colors = [(0, 0, 0)] * 256
        colors[17:19] = [ORANGE[:3], CYAN[:3]]
        fixture = _indexed_bmp(1, 1, bytes([17]), tuple(colors))
        costume.write_bytes(COST)
        palette.write_bytes(fixture)
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        try:
            for viewport in ({"width": 390, "height": 844}, {"width": 1440, "height": 900}):
                page = browser.new_page(viewport=viewport)
                page.set_default_timeout(30000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                if viewport["width"] == 390:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True).click()
                page.locator("#native-costume-view-source input[type=file]").set_input_files(str(costume))
                page.locator("#native-costume-view-palette input[type=file]").set_input_files(str(palette))
                locator = page.locator("#native-costume-view-animation")
                combo = locator.get_by_role("combobox")
                expect(combo).to_have_value("Einzelbild")
                number = page.locator("#native-costume-view-animation-step input")
                status = page.locator("#native-costume-view-status textarea")
                image_box = page.locator("#native-costume-view-image")

                def choose(label):
                    combo.click()
                    locator.get_by_role("option", name=label, exact=True).click()
                    expect(combo).to_have_value(label)

                def capture(label, step, cyan):
                    expect(number).to_have_value(str(step))
                    expect(status).to_have_value(
                        f"Schritt {step} · mit Wiederholung · 8 × 8 Pixel · Anker (-4, -4)")
                    image_box.scroll_into_view_if_needed()
                    page.wait_for_function("""expected => {
                      const image = document.querySelector('#native-costume-view-image img');
                      if (!image?.complete || image.naturalWidth !== 8 || image.naturalHeight !== 8) return false;
                      const canvas = new OffscreenCanvas(8, 8);
                      const ctx = canvas.getContext('2d');
                      ctx.drawImage(image, 0, 0);
                      const pixels = ctx.getImageData(0, 0, 8, 8).data;
                      let cyan = 0;
                      for (let i=0; i<pixels.length; i+=4) {
                        if (pixels[i]===62 && pixels[i+1]===208 && pixels[i+2]===220 && pixels[i+3]===255) cyan++;
                      }
                      return cyan === expected;
                    }""", arg=cyan)
                    preview = image_box.locator("img").first
                    response = page.request.get(preview.evaluate("(image) => image.src"))
                    assert response.ok
                    payload = response.body()
                    with Image.open(BytesIO(payload)) as image:
                        pixels = list(image.convert("RGBA").getdata())
                        assert pixels.count(CYAN) == cyan and pixels.count(ORANGE) == 64 - cyan
                    filename = f"{viewport['width']}-{label}.png"
                    (output / filename).write_bytes(payload)
                    records.append({"viewport": viewport, "state": label, "step": step,
                                    "file": filename, "overlay_pixels": cyan,
                                    "png_sha256": sha256(payload).hexdigest()})

                choose("Animation 12 · Süd")
                capture("initial", 1, 15)
                number.fill("2")
                number.press("Tab")
                capture("second-pose", 2, 9)
                choose("Animation 8 · Süd")
                capture("walk-hides-overlay", 1, 0)
                choose("Animation 24 · Süd")
                capture("restore-second-pose", 1, 9)
                choose("Animation 8 · Süd")
                capture("hidden-before-step", 1, 0)
                number.fill("2")
                number.press("Tab")
                capture("hidden-while-advancing", 2, 0)
                choose("Animation 24 · Süd")
                capture("restore-first-pose", 1, 15)
                page.locator("#native-costume-view-reset").click()
                expect(status).to_have_value("Schritt 1: keine sichtbare Ebene.")
                expect(image_box.locator("img")).to_have_count(0)
                page.screenshot(path=str(output / f"studio-{viewport['width']}.png"))
                page.close()
            assert costume.read_bytes() == COST and palette.read_bytes() == fixture
            (output / "native-costume-pose-session-browser.json").write_text(json.dumps({
                "passed": True, "cost_sha256": sha256(COST).hexdigest(), "records": records,
                "neutral_reset_cleared_preview": True,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
