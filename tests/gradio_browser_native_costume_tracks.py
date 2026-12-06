"""Inspect a real native walk cycle and a one-shot gesture in the regular Studio."""

from hashlib import sha256
from io import BytesIO
import json
import re
from pathlib import Path
import sys
import tempfile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from test_scumm_costume_tracks import PILOT
from test_scumm_costume_view import PALS

POSES = (
    "d7029c2308e169d29bda8233430a3fc3403c89e1f28ecc0072b2be6a91f8f943",
    "ef0ba8ef877e5d408451c761261ddc95c8d0553aa65a6d0ca64c9cfae1695662",
    "6c4c17760a2f1c731c43301920577d09a5c785f089f96bac4097403174ca92c6",
)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    records = []
    playback = []
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        base = Path(work)
        costume, palette = base / "station-pilot.cost", base / "station.pals"
        costume.write_bytes(PILOT)
        palette.write_bytes(PALS)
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
                preview = image_box.locator("img").first

                def choose(label):
                    combo.click()
                    locator.get_by_role("option", name=label, exact=True).click()
                    expect(combo).to_have_value(label)

                def capture(step, label, expected, changed=False):
                    prior = preview.get_attribute("src") if changed else None
                    if number.input_value() != str(step):
                        number.fill(str(step))
                        number.press("Tab")
                    expect(status).to_have_value(
                        f"Schritt {step} · {label} · 24 × 32 Pixel · Anker (-12, -31)")
                    image_box.scroll_into_view_if_needed()
                    expect(preview).to_be_visible()
                    if prior:
                        expect(preview).not_to_have_attribute("src", prior)
                    response = page.request.get(preview.evaluate("(image) => image.src"))
                    assert response.ok
                    payload = response.body()
                    with Image.open(BytesIO(payload)) as image:
                        assert image.size == (24, 32)
                        digest = sha256(image.convert("RGBA").tobytes()).hexdigest()
                    assert digest == expected, (label, step, digest)
                    artifact = f"{viewport['width']}-{len(records)}.png"
                    (output / artifact).write_bytes(payload)
                    records.append({"viewport": viewport, "step": step, "file": artifact,
                                    "png_sha256": sha256(payload).hexdigest(), "rgba_sha256": digest})

                choose("Animation 8 · West")
                capture(1, "mit Wiederholung", POSES[0])
                capture(2, "mit Wiederholung", POSES[1], changed=True)
                capture(3, "mit Wiederholung", POSES[0], changed=True)
                choose("Animation 24 · West")
                capture(1, "ohne Wiederholung", POSES[2])
                capture(4, "ohne Wiederholung", POSES[2])
                play = page.locator("#native-costume-view-play")
                choose("Animation 8 · West")
                capture(1, "mit Wiederholung", POSES[0])
                expect(play).to_have_text("Abspielen")
                play.click()
                expect(play).to_have_text("Pause")
                expect(status).to_have_value(re.compile(r"Schritt (?:[2-9]|[1-9]\d+) · mit Wiederholung"))
                play.click()
                expect(play).to_have_text("Abspielen")
                paused = status.input_value()
                step_at_pause = int(paused.split()[1])
                assert step_at_pause >= 2
                page.wait_for_timeout(900)
                expect(status).to_have_value(paused)
                capture(step_at_pause, "mit Wiederholung", POSES[(step_at_pause - 1) % 2])
                play.click()
                expect(play).to_have_text("Pause")
                page.wait_for_function(
                    "(last) => Number(document.querySelector('#native-costume-view-animation-step input').value) > last",
                    arg=step_at_pause)
                play.click()
                expect(play).to_have_text("Abspielen")
                resumed = int(status.input_value().split()[1])
                assert resumed > step_at_pause

                choose("Animation 24 · West")
                capture(1, "ohne Wiederholung", POSES[2])
                play.click()
                page.wait_for_timeout(650)
                expect(play).to_have_text("Abspielen")
                expect(number).to_have_value("1")
                expect(status).to_have_value("Schritt 1 · ohne Wiederholung · 24 × 32 Pixel · Anker (-12, -31)")
                playback.append({"viewport": viewport, "loop_paused_at": step_at_pause,
                                 "loop_resumed_to": resumed, "one_shot_stopped_at": 1})
                page.screenshot(path=str(output / f"studio-{viewport['width']}.png"))
                page.close()
            assert costume.read_bytes() == PILOT and palette.read_bytes() == PALS
            (output / "native-costume-tracks-browser.json").write_text(json.dumps({
                "passed": True, "cost_sha256": sha256(PILOT).hexdigest(), "records": records, "playback": playback,
            }, indent=2) + "\n")
        except Exception:
            page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
