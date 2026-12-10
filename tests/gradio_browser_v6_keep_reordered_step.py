"""Prepared regression for a selected action surviving repeated reorder clicks."""
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import DelayStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from station_wait_room_cue_fixture import PANEL, ROOM, input_project


def prepare():
    story, raw = parse_studio_project(input_project())
    for seconds in (1, 2):
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, seconds)
    return story, raw


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = prepare()
    seed, save = output / "seed.studio.json", output / "reorder.studio.json"
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        page = app.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        open_project(page, seed, False)
        select(page, "native-hotspot", PANEL)
        select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
        choices = page.locator("#native-action-step-pick")
        selection = choices.get_by_role("combobox")
        report = page.locator("#native-action-steps textarea")
        selection.click()
        choices.get_by_role("option").filter(has_text=re.compile(r"^3\. Warten: 2")).click()
        # Do not reselect after each reorder: it is the user's same step.
        for number in (2, 1):
            page.locator("#native-action-step-up").click()
            expect(selection).to_have_value(re.compile(rf"^{number}\. Warten: 2"))
            expect(report).to_have_value(re.compile(rf"^{number}\. Warten: 2", re.M))
        page.get_by_role("button", name="Schritt nach unten", exact=True).click()
        expect(selection).to_have_value(re.compile(r"^2\. Warten: 2"))
        download(page, "studio-project-save", "studio-project-download", save)
        fresh = app.new_page(viewport={"width": 430, "height": 900})
        open_project(fresh, save, True)
        select(fresh, "native-hotspot", PANEL)
        select(fresh, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
        expect(fresh.locator("#native-action-steps textarea")).to_have_value(re.compile(r"^2\. Warten: 2", re.M))
        app.close()

    saved_story, saved_raw = parse_studio_project(save.read_text())
    assert saved_story == story
    [seq] = [item for item in parse_document(saved_raw).interaction_sequences
             if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, "Pull")]
    assert [step.seconds for step in seq.steps if isinstance(step, DelayStep)] == [2, 1]


if __name__ == "__main__":
    run(Path(sys.argv[1]))
