"""Use the existing shadow action to select and retain a source range."""
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_shadow import ROOM_SHADOW_KIND, RoomShadowStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_steps
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_room_shadow import fixture, ROOM, PANEL


def verify(project, comparison_end):
    _, raw = parse_studio_project(project.read_text())
    document = parse_document(raw)
    shadow, = (step for sequence in document.interaction_sequences
               if (sequence.room, sequence.hotspot_id, sequence.verb) == (ROOM, PANEL, "Open")
               for step in sequence.steps if isinstance(step, RoomShadowStep))
    assert shadow == RoomShadowStep(128, 128, 128, 0, comparison_end, (5, 5)), shadow


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, authored, edited = (output / name for name in ("seed.studio.json", "authored.studio.json",
                                                        "edited.studio.json"))
    story, raw = fixture()
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        exe = os.environ.get("STUDIO_TEST_CHROMIUM")
        launch = {"executable_path": exe} if exe else {"channel": "chrome"}
        app = pw.chromium.launch(**launch, args=["--no-sandbox"])
        expect.set_options(timeout=30000)
        for width, source, saved in ((1440, seed, authored), (430, authored, edited)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)

                def field(id):
                    return page.locator(f"#{id} input:not([type=hidden]), #{id} textarea")

                def fill(id, value):
                    widget = field(id)
                    expect(widget).to_be_visible()
                    widget.fill(value)
                    widget.press("Tab")

                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-hotspot", PANEL)
                    select(page, "native-action-verb", "Open")
                    select(page, "native-action-kind", ROOM_SHADOW_KIND)
                    for name, value in (("native-action-x", "0"), ("native-action-y", "16"),
                                        ("native-action-subtitle", "128, 128, 128"),
                                        ("native-shadow-first", "5"), ("native-shadow-last", "5")):
                        fill(name, value)
                    page.locator("#native-action-add").click()
                    expect(steps).to_have_value(re.compile("Vergleich 0–16.*betroffen: 5–5"))
                    verify_end = 16
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                    _, raw = parse_studio_project(source.read_text())
                    summaries = sequence_steps(raw, f"{ROOM}|{PANEL}|Open")
                    number, summary = next((i, text) for i, text in enumerate(summaries, 1)
                                           if text.startswith(ROOM_SHADOW_KIND))
                    select(page, "native-action-step-pick", f"{number}. {summary}")
                    expect(field("native-shadow-first")).to_have_value("5")
                    expect(field("native-shadow-last")).to_have_value("5")
                    fill("native-action-y", "15")
                    page.locator("#native-action-replace").click()
                    expect(steps).to_have_value(re.compile("Vergleich 0–15.*betroffen: 5–5"))
                    verify_end = 15
                download(page, "studio-project-save", "studio-project-download", saved)
                verify(saved, verify_end)
            except Exception:
                page.screenshot(path=str(output / f"shadow-{width}.png"))
                (output / f"shadow-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
