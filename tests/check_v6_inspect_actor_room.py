"""Observe a remote actor's actual named room before and after transfer."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import ACTOR_TRANSFER_KIND, append_sequence_step
from check_v6_named_native_inspection import native
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
ACTOR, DEST = "SpeakerRobot", "Reactor"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ACTOR_TRANSFER_KIND, ACTOR, None, DEST, 0, 100, 110)
    rooms = [room.name for room in parse_document(raw).rooms]
    return canonical_studio_project(story, raw), (rooms.index(ROOM) + 1, rooms.index(DEST) + 1)


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    saved, readings = seed()
    value = f"inspection-actor-room:{ACTOR}"
    source.write_text(saved)
    normal = output / "normal.zip"
    mobile = output / "normal-mobile.zip"
    viewports = ((1440, normal), (430, mobile))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, archive in viewports:
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                download(page, "native-game-export-button", "native-game-export-file", archive)
                if width == 430:
                    assert normal.read_bytes() == mobile.read_bytes()
                target = "Close"
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {target} [sonst/immer]")
                label = "Figur: aktueller Raum: Wartungsroboter"
                select(page, "native-inspection-value", label)
                if width == 1440:
                    continue
                diagnostic = output / f"{target}-diagnostic.zip"
                download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                folder = output / target
                folder.mkdir()
                log = native(normal, diagnostic, folder, value=value, readings=readings,
                             frame_area=(310, 347, 712, 370), run_control=True,
                             target_verb=target, warmup_verb=None,
                             target_point=(329, 270), pause_color=(255, 222, 74))
                expected = f"{label}: vorher {ROOM}, nachher {DEST}"
                page.locator("#native-inspection-log input[type=file]").set_input_files(str(log))
                expect(page.locator("#native-inspection-result textarea")).to_have_value(expected)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.output)
