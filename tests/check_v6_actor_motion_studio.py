"""Read real actor motion at the Studio's existing native test point."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_native_inspection import NativeInspectionPoint, inspection_value_choices
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from check_v6_named_native_inspection import native
from check_v6_room_state_native_inspection import PANEL, ROOM
from examples.build_station import EXAMPLE, author_project

TECH, ROBOT = "SpeakerTechnician", "SpeakerRobot"
CASES = (
    ("Close", (("x", TECH, (32, 84)), ("y", TECH, (85, 105)),
               ("x", ROBOT, (288, 288)), ("moving", TECH, (0, 0)))),
    ("Pull", (("moving", TECH, (0, 1)), ("moving", ROBOT, (0, 0)))),
    ("LookAt", (("moving", TECH, (0, 0)), ("x", TECH, (32, 103)))),
)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Actor versetzen", TECH, None,
                               None, None, x=84, y=105)
    for verb in ("Pull", "LookAt"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor laufen lassen", TECH, None,
                                   None, None, x=103, y=137)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Auf Actor warten", TECH, None, None, None)
    return story, raw


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source = output / "station-existing.studio.json"
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    doc = parse_document(raw)
    normal, mobile = (output / name for name in ("normal.zip", "normal-mobile.zip"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, archive in ((1440, normal), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                download(page, "native-game-export-button", "native-game-export-file", archive)
                if width == 430:
                    assert normal.read_bytes() == mobile.read_bytes()
                select(page, "native-hotspot", PANEL)
                for target, watch in CASES if width == 430 else CASES[:1]:
                    identity = f"{ROOM}|{PANEL}|{target}"
                    choices = {value: label for label, value in inspection_value_choices(doc, identity)}
                    keys = tuple((f"inspection-actor-{axis}:{actor}", pair) for axis, actor, pair in watch)
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {target} [sonst/immer]")
                    select(page, "native-inspection-value", choices[keys[0][0]])
                    extra = page.locator("#native-inspection-extra")
                    combo = extra.get_by_role("combobox")
                    expect(combo).to_be_visible()
                    bounds = combo.bounding_box()
                    assert bounds and bounds["width"] >= 24 and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                    for key, _ in keys[1:]:
                        combo.click()
                        extra.get_by_role("option", name=choices[key], exact=True).click()
                    if width == 1440:
                        continue
                    diagnostic = output / f"{target}-diagnostic.zip"
                    download(page, "native-inspection-build", "native-inspection-file", diagnostic)
                    folder = output / target
                    folder.mkdir()
                    log = native(normal, diagnostic, folder, value=keys[0][0], readings=keys[0][1],
                                 extra_readings=keys[1:], frame_area=(310, 347, 712, 370),
                                 target_verb=target, target_point=(329, 270), warmup_verb="Open",
                                 warmup_point=(329, 270), warmup_seconds=1,
                                 pause_color=(255, 222, 74), run_control=target == "Close")
                    lines = ["Messung 1"]
                    for key, (old, new) in keys:
                        point = NativeInspectionPoint(identity, key, "stationtest1")
                        lines.append(f"{choices[key]}: vorher {point.display_value(old)}, nachher {point.display_value(new)}")
                    upload = page.locator("#native-inspection-log")
                    clear = upload.get_by_role("button", name="Clear", exact=True)
                    if clear.is_visible():
                        clear.click()
                    upload.locator("input[type=file]").set_input_files(str(log))
                    expect(page.locator("#native-inspection-result textarea")).to_have_value("\n".join(lines))
                    # Explicitly reset the page between cases to avoid carrying selected
                    # values or uploaded log files to a different interaction.
                    if target != CASES[-1][0]:
                        open_project(page, source, True)
                        select(page, "native-hotspot", PANEL)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
