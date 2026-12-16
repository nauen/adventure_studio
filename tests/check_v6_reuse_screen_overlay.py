"""Extract and re-use a real transparent SCUMM image via the normal Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND
from gradio_browser_v6_costume_preload import download, select
from gradio_browser_v6_screen_overlay import ROOM, DOOR, VERB, X, Y, SECONDS, PNG_NAME, verify

ORIGINAL = "d05f53066485ee820929d35fef0145a6ca64a1387733e97fe8d15686c03c3b32"


def digest(data):
    return sha256(data).hexdigest()


def linked(path):
    with ZipFile(path) as archive:
        return {key: digest(archive.read(key)) for key in ("tentacle.000", "tentacle.001")}


def run(evidence, out):
    out.mkdir(parents=True, exist_ok=True)
    seed, source, saved = (out / n for n in ("seed.studio.json", "original.zip", "reused.studio.json"))
    with ZipFile(evidence) as archive:
        seed.write_bytes(archive.read("seed.studio.json"))
        source.write_bytes(archive.read("adventure.zip"))
        source_project = archive.read("overlay.studio.json").decode()
        prior = json.loads(archive.read("native-overlay-report.json"))
    assert digest(source.read_bytes()) == ORIGINAL and prior["passed"] and prior["ending_exit_codes"] == [0, 0]
    story, original = parse_studio_project(source_project)
    baseline = verify(original)
    expected = next(step for seq in baseline.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) ==
                    (ROOM, DOOR, VERB) for step in seq.steps if type(step).__name__ == "ScreenOverlayStep")
    mobile_image, desktop_image = (out / str(w) / PNG_NAME for w in (430, 1440))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, png in ((1440, seed, desktop_image), (430, saved, mobile_image)):
            png.parent.mkdir(exist_ok=True)
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(start))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native.click()
                expect(native).to_have_attribute("aria-selected", "true")
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(source))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile(r"original.zip:"))
                select(page, "native-export-inspect-room", "Raum 5")
                select(page, "native-export-inspect-kind", "OBIM")
                select(page, "native-export-inspect-entry", "Raum 5 · OBIM · Position 6")
                select(page, "native-export-object-state", "Zustand 1 · Raumgrafik")
                if width == 1440:
                    plain = out / "room-art.png"
                    download(page, "native-export-object-save", "native-export-object-file", plain)
                    with Image.open(plain) as im:
                        assert "transparency" not in im.info
                select(page, "native-export-object-state", "Zustand 1 · Transparente Einblendung")
                download(page, "native-export-object-save", "native-export-object-file", png)
                with Image.open(png) as bitmap:
                    assert bitmap.info["transparency"] == 255 and bitmap.mode == "P"
                    assert bitmap.convert("RGBA").tobytes() == expected.rgba

                select(page, "native-room", ROOM)
                select(page, "native-hotspot", DOOR)
                if width == 1440:
                    select(page, "native-action-verb", VERB)
                    combo = page.locator("#native-action-kind [role=combobox]")
                    combo.click()
                    combo.fill(SCREEN_OVERLAY_KIND)
                    combo.press("ArrowDown")
                    page.get_by_role("option", name=SCREEN_OVERLAY_KIND, exact=True).click()
                    for axis, value in (("x", X), ("y", Y), ("amount", SECONDS)):
                        page.locator(f"#native-action-{axis} input").fill(str(value))
                    page.locator("#native-overlay-file input[type=file]").set_input_files(str(png))
                    expect(page.locator("#native-overlay-file")).to_contain_text(PNG_NAME)
                    page.locator("#native-action-add").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(SCREEN_OVERLAY_KIND)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and verify(saved_raw) == baseline
                select(page, "native-condition-sequence", f"{ROOM} / {DOOR} / {VERB} [sonst/immer]")
                select(page, "native-action-step-pick", f"2. {SCREEN_OVERLAY_KIND}: {PNG_NAME}, {SECONDS} s bei ({X}, {Y})")
                expect(page.locator("#native-overlay-name :is(input,textarea)")).to_have_value(PNG_NAME)
                download(page, "native-game-export-button", "native-game-export-file", out / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(out / f"chrome-{width}-failure.png"), timeout=10000)
                (out / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop_image.read_bytes() == mobile_image.read_bytes()
    desktop, mobile = (out / f"game-{w}.zip" for w in (1440, 430))
    assert desktop.read_bytes() == mobile.read_bytes()
    original_linked, rebuilt_linked = linked(source), linked(mobile)
    (out / "overlay-reuse-browser.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "archive_sha256": digest(mobile.read_bytes()), "original_linked": original_linked,
        "linked_sha256": rebuilt_linked, "can_reuse_original_stock_evidence": original_linked == rebuilt_linked,
        "png_sha256": digest(mobile_image.read_bytes()),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
