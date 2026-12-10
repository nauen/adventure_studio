"""Author two genuine runtime values and read what the regular actions stored."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_game_state_sample import GAME_STATE_VALUE_KIND, SampleGameStateStep
from adventure_studio.scumm_project import INVENTORY_GIVE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from check_v6_named_native_inspection import native
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VARIANT = f"{ROOM} / {PANEL} / Close [sonst/immer]"
VALUES = (
    ("Objektzustand: Ersatzrelais", "object-state:Relay", "SavedRelayState", (9, 0)),
    ("Inventaranzahl: Wartungsroboter", "inventory-count:SpeakerRobot", "SavedRobotItems", (9, 1)),
)
CROSS_ROOM_VALUES = (
    ("Objektzustand (Control): Werkzeug", "object-state:Control::Tool", "RemoteToolState", (9, 1)),
)



def seed(values=VALUES):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for _, _, var, _ in values:
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, "var:" + var, 9)
    if values == VALUES:
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Gegenstand aufnehmen",
                                   None, None, "Relay", None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", INVENTORY_GIVE_KIND,
                                   "SpeakerRobot", None, "Relay", None)
    return story, raw


def run(output, values=VALUES):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed(values)
    source, saved = (output / name for name in ("seed.studio.json", "authored.studio.json"))
    desktop, phone = (output / name for name in ("desktop.zip", "phone.zip"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, source, desktop), (430, saved, phone)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Close")
                    for label, _, var, _ in values:
                        select(page, "native-action-kind", GAME_STATE_VALUE_KIND)
                        select(page, "native-action-actor", label)
                        select(page, "native-action-target", f"Variable: {var}")
                        page.locator("#native-action-add").click()
                        expect(report).to_have_value(re.compile(re.escape(var)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    assert parse_document(saved_raw).rooms == parse_document(raw).rooms
                    actual, = [s for s in parse_document(saved_raw).interaction_sequences
                               if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close")]
                    assert [s for s in actual.steps if isinstance(s, SampleGameStateStep)] == [
                        SampleGameStateStep(var, source) for _, source, var, _ in values
                    ]
                else:
                    select(page, "native-condition-sequence", VARIANT)
                    for _, _, var, _ in values:
                        expect(report).to_have_value(re.compile(re.escape(var)))
                download(page, "native-game-export-button", "native-game-export-file", archive)
                if width != 430:
                    continue
                assert desktop.read_bytes() == phone.read_bytes()
                with ZipFile(phone) as game:
                    room_binary = bytes(n ^ 0x69 for n in game.read("tentacle.001"))
                    assert b"AS-DIAG " not in room_binary
                for _, _, var, _ in values:
                    select(page, "native-inspection-value", var)
                    download(page, "native-inspection-build", "native-inspection-file", output / f"{var}-test.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        browser.close()

    for index, (_, _, name, readings) in enumerate(values):
        out = output / name
        out.mkdir()
        native(phone, output / f"{name}-test.zip", out, value=name, readings=readings,
               frame_area=(380, 240, 680, 382), run_control=index == 0)


if __name__ == "__main__":
    run(Path(sys.argv[1]), CROSS_ROOM_VALUES if "--cross-room" in sys.argv[2:] else VALUES)
