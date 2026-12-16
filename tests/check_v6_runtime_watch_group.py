"""One real Testspiel point measures two related values during one visit."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import INVENTORY_GIVE_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from check_v6_named_native_inspection import native
from check_v6_room_state_native_inspection import CASES, PANEL, ROOM
from examples.build_station import EXAMPLE, author_project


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
    (p_label, p_value, p_pair, _), (e_label, e_value, e_pair, _) = CASES
    normal, mobile, diagnostic = (output / name for name in ("normal.zip", "normal-mobile.zip", "diagnostic.zip"))
    expected = ("Messung 1\n" + "\n".join(f"{label}: vorher {old}, nachher {new}"
                                          for label, (old, new) in ((p_label, p_pair), (e_label, e_pair))))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, normal), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                download(page, "native-game-export-button", "native-game-export-file", path)
                if width == 1440:
                    continue
                assert normal.read_bytes() == mobile.read_bytes()
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                select(page, "native-inspection-value", p_label)
                extra = page.locator("#native-inspection-extra")
                combo = extra.get_by_role("combobox")
                expect(combo).to_be_visible()
                box = combo.bounding_box()
                assert box and box["width"] >= 24 and 0 <= box["x"] <= box["x"] + box["width"] <= width + 1
                combo.click()
                extra.get_by_role("option", name=e_label, exact=True).click()
                download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                log = native(normal, diagnostic, output, value=p_value, readings=p_pair,
                             frame_area=(380, 240, 680, 382), extra_readings=((e_value, e_pair),))
                page.locator("#native-inspection-log input[type=file]").set_input_files(str(log))
                expect(page.locator("#native-inspection-result textarea")).to_have_value(expected)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
