"""Normal Studio watch for a running cue: browser to stock ScummVM and back."""
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, ROOM_CUE_STOP, append_sequence_step, edit_room_cue_action, save_room_cue,
)
from check_v6_named_native_inspection import native
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
LOCAL, INDEPENDENT = "Wartungsablauf", "Stationsalarm"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, local = save_room_cue(raw, ROOM, None, LOCAL)
    raw, global_cue = save_room_cue(raw, ROOM, None, INDEPENDENT, scope="game")
    for cue in (local, global_cue):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=45)
    for verb, kind, cue in (("LookAt", ROOM_CUE_START, global_cue),
                            ("Open", ROOM_CUE_START, local), ("Close", ROOM_CUE_STOP, local)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, kind, None, None, cue, None)
    return canonical_studio_project(story, raw), "cue-running:" + local, "cue-running:" + global_cue


def run(output, frozen_desktop=None):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    saved, value, independent = seed()
    normal = output / "normal.zip"
    mobile = output / "normal-mobile.zip"
    if frozen_desktop is None:
        source.write_text(saved)
        viewports = ((1440, normal), (430, mobile))
    else:
        source_bytes = (frozen_desktop / "station-existing.studio.json").read_bytes()
        assert source_bytes == saved.encode(), "Frozen desktop project differs from the current product seed"
        source.write_bytes(source_bytes)
        package = (frozen_desktop / "normal.zip").read_bytes()
        assert sha256(package).hexdigest() == "8c321ed59f9b029cfe443c7ff508780f2aaf833b1ba07e4c9b023f3f6f576641"
        normal.write_bytes(package)
        viewports = ((430, mobile),)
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
                target, warmup = ("Open", "LookAt") if width == 1440 else ("Close", "Open")
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {target} [sonst/immer]")
                local_label = f"Ablauf läuft: {LOCAL}"
                select(page, "native-inspection-value", local_label)
                extra = page.locator("#native-inspection-extra")
                combo = extra.get_by_role("combobox")
                expect(combo).to_be_visible()
                bounds = combo.bounding_box()
                assert bounds and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                combo.click()
                independent_label = f"Ablauf läuft: {INDEPENDENT}"
                extra.get_by_role("option", name=independent_label, exact=True).click()
                diagnostic = output / f"{target}-diagnostic.zip"
                download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                folder = output / target
                folder.mkdir()
                readings, other = ((0, 1), (1, 1)) if width == 1440 else ((1, 0), (0, 0))
                log = native(normal, diagnostic, folder, value=value, readings=readings,
                             frame_area=(310, 347, 712, 370), run_control=width == 430,
                             extra_readings=((independent, other),), target_verb=target,
                             warmup_verb=warmup, warmup_seconds=1, target_point=(329, 270),
                             reset_walk=(480, 426), pause_color=(255, 222, 74))
                flag = ("nein", "ja")
                expected = ("Messung 1\n" + "\n".join(f"{label}: vorher {flag[old]}, nachher {flag[new]}"
                            for label, (old, new) in ((local_label, readings), (independent_label, other))))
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
    parser.add_argument("--frozen-desktop", type=Path,
                        help="Verify and reuse the exact preserved desktop game while checking the mobile route.")
    args = parser.parse_args()
    run(args.output, args.frozen_desktop)
