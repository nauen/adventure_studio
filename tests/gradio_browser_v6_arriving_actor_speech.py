"""Author a named speaker in the room reached by a regular actor transfer."""
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields
from check_v6_named_actor_room import ACTOR, DESTINATION, seed

SUBTITLE = "Der Roboter ist jetzt hier."
KEY = f"{DESTINATION}|Tool|Open"


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    actor = next(a for a in parse_document(raw).actors if a.id == ACTOR)
    name = actor.display_name or actor.id
    source, saved = (output / name for name in ("source.studio.json", "saved.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", DESTINATION)
                select(page, "native-hotspot", "Tool")
                if width == 1440:
                    select(page, "native-action-verb", "Open")
                    choose_action(page, "Gesprochene Zeile")
                    select(page, "native-action-actor", name)
                    page.locator("#native-action-subtitle input, #native-action-subtitle textarea").fill(SUBTITLE)
                    page.locator("#native-action-add").click()
                    select(page, "native-condition-sequence", f"{DESTINATION} / Tool / Open [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(SUBTITLE)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, reopened = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    assert sequence_step_fields(reopened, KEY, 0)[:2] == ("Gesprochene Zeile", ACTOR)
                else:
                    select(page, "native-condition-sequence", f"{DESTINATION} / Tool / Open [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(rf"{ACTOR}.*{re.escape(SUBTITLE)}"))
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    browser(Path(sys.argv[1]))
