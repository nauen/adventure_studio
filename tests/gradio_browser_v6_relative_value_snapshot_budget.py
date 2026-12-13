"""Activate Escape in a larger value-changing interaction in the normal Studio."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
START, DONE, READY = ("AS_RELATIVE_" + name for name in ("START", "DONE", "READY"))


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    names = [f"RelayValue{i}" for i in range(12)]

    def append(project, verb, kind, name=None, amount=None, label=None):
        return append_sequence_step(project, ROOM, PANEL, verb, kind, None, None,
                                    "var:" + name if name else None, amount, subtitle=label)

    raw = append(raw, "Close", "Spielvariable setzen", "PersistentCount", 41)
    raw = append(raw, "Close", DEBUG_CHECKPOINT_KIND, label=READY)
    for i, name in enumerate(names):
        raw = append(raw, "Pull", "Spielvariable setzen", name, i)
    raw = append(raw, "Pull", DEBUG_CHECKPOINT_KIND, label=START)
    raw = append(raw, "Pull", "Warten", amount=4)
    for name in names:
        raw = append(raw, "Pull", "Spielvariable ändern", name, -1)
    raw = append(raw, "Pull", "Spielvariable ändern", "PersistentCount", 3)
    raw = append(raw, "LookAt", DEBUG_CHECKPOINT_KIND, label=DONE)
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:PersistentCount", 44,
                                 second_target="var:" + names[0], second_value=-1,
                                 additional_conditions=[("and", "var:" + name, "==", i - 1)
                                                        for i, name in enumerate(names) if i])
    return story, raw


def run(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    story, raw = fixture()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                skip = page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)
                if width == 1440:
                    expect(skip).not_to_be_checked()
                    skip.check()
                    page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
                    expect(page.locator("#native-project-report textarea, #native-project-report input")).to_have_value(
                        "Escape-Überspringen gespeichert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    expect(skip).to_be_checked()
                    mobile = output / "mobile.studio.json"
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert saved.read_bytes() == mobile.read_bytes()
                if export:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    out_story, encoded = parse_studio_project(saved.read_text())
    assert out_story == story
    [sequence] = [row for row in parse_document(encoded).interaction_sequences
                  if (row.room, row.hotspot_id, row.verb) == (ROOM, PANEL, "Pull")]
    assert sequence.skippable and len(sequence.steps) == 27
    if export:
        assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]), export=os.environ.get("CHECK_EDITOR_ONLY") != "1")
