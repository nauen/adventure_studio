"""Author the remote object state in the existing Studio form, not in JSON."""
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import ObjectStateStep, parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import set_sequence_skippable
from examples.build_station import EXAMPLE, author_project
from test_v6_set_cross_room_object_state import IDENTITY, KIND, PANEL, REMOTE, ROOM, VERB, append
from adventure_studio.studio_sequences import append_sequence_step

STARTED, READY = "AS_REMOTE_WAIT_BEGUN", "AS_REMOTE_CONTROL_READY"
LABEL = "Werkzeug (Control)"


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed, desktop, mobile = (output / name for name in ("source.studio.json", "saved.studio.json", "mobile.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, VERB, DEBUG_CHECKPOINT_KIND, None, None, None, None, subtitle=STARTED)
    raw = append(raw, "Warten", None, 4)
    raw = set_sequence_skippable(raw, IDENTITY, True)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, condition_target=REMOTE, condition_state=0, subtitle=READY)
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        launch = ({"executable_path": os.environ["CHROME_EXECUTABLE"]} if os.environ.get("CHROME_EXECUTABLE")
                  else {"channel": "chrome"})
        browser = pw.chromium.launch(**launch, headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, seed), (430, desktop)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                steps = page.locator("#native-action-steps textarea")
                value = page.locator("#native-action-amount input")
                target = page.locator("#native-action-target").get_by_role("combobox")
                if width == 1440:
                    select(page, "native-hotspot", PANEL)
                    for verb, state in ((VERB, 0), ("Open", 1)):
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", KIND)
                        select(page, "native-action-target", LABEL)
                        value.fill(str(state))
                        value.press("Tab")
                        page.locator("#native-action-add").click()
                        expect(steps).to_have_value(re.compile(rf"Objekt {REMOTE}: Zustand {state}"))
                    download(page, "studio-project-save", "studio-project-download", desktop)
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {VERB} [sonst/immer]")
                    expect(steps).to_have_value(re.compile(rf"Objekt {REMOTE}: Zustand 0"))
                    step = page.locator("#native-action-step-pick")
                    step.get_by_role("combobox").click()
                    step.get_by_role("option", name=re.compile(rf"Objekt {REMOTE}: Zustand 0")).click()
                    expect(target).to_have_value(LABEL)
                    expect(value).to_have_value("0")
                    bounds = target.bounding_box()
                    assert bounds and 0 <= bounds["x"] < bounds["x"] + bounds["width"] <= width + 1
                    page.locator("#native-action-replace").click()
                    expect(steps).to_have_value(re.compile(rf"Objekt {REMOTE}: Zustand 0"))
                    download(page, "studio-project-save", "studio-project-download", mobile)
                    assert desktop.read_bytes() == mobile.read_bytes()
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    saved_story, encoded = parse_studio_project(desktop.read_text())
    assert saved_story == story
    doc = parse_document(encoded)
    for verb, state in ((VERB, 0), ("Open", 1)):
        [action] = [item for item in doc.interaction_sequences if
                    (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        assert action.steps[-1] == ObjectStateStep(REMOTE, state)
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
