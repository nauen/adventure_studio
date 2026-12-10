"""Measure native room and inventory state through the existing visual test route."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import INVENTORY_GIVE_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from check_v6_named_native_inspection import native
from examples.build_station import EXAMPLE, author_project


ROOM, PANEL = "Service", "StatusPanel"
CASES = (
    ("Objektzustand: Ersatzrelais", "object-state:Relay", (1, 0), "object"),
    ("Inventaranzahl: Wartungsroboter", "inventory-count:SpeakerRobot", (0, 1), "inventory"),
)


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Gegenstand aufnehmen",
                               None, None, "Relay", None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", INVENTORY_GIVE_KIND,
                               "SpeakerRobot", None, "Relay", None)
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        normal = output / "normal.zip"
        mobile = output / "normal-mobile.zip"
        for width, path in ((1440, normal), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                download(page, "native-game-export-button", "native-game-export-file", path)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                if width == 430:
                    assert normal.read_bytes() == mobile.read_bytes()
                cases = CASES if width == 430 else CASES[:1]
                for label, variable, readings, key in cases:
                    scope = page.locator("#native-inspection-value")
                    box = scope.get_by_role("combobox")
                    expect(box).to_be_visible()
                    if box.input_value() != label:
                        box.click()
                        box.fill(label)
                        box.press("ArrowDown")
                        scope.get_by_role("option", name=label, exact=True).click()
                    expect(box).to_have_value(label)
                    bounds = box.bounding_box()
                    assert bounds and bounds["height"] >= 24 and bounds["width"] >= 24
                    assert 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width + 1
                    diagnostic = output / f"{key}-{width}-diagnostic.zip"
                    download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                    if width == 430:
                        folder = output / key
                        folder.mkdir()
                        log = native(normal, diagnostic, folder, value=variable, readings=readings,
                                     frame_area=(380, 240, 680, 382), run_control=key == "object")
                        page.locator("#native-inspection-log input[type=file]").set_input_files(str(log))
                        expect(page.locator("#native-inspection-result textarea")).to_have_value(
                            f"{label}: vorher {readings[0]}, nachher {readings[1]}")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
