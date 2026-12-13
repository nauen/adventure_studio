"""Use the normal cue form to choose a verb-specific fallback at two widths."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_custom_verb, save_room_cue
from check_v6_gamewide_action_feedback import LABEL, NAME, ROOM, seed as general_fixture

OPEN, CUSTOM, VERB_LABEL = "Hinweis beim Öffnen", "Hinweis beim Prüfen", "Prüfen"
CASES = ((NAME, "Alle unbelegten Verben", None), (OPEN, "Öffnen", "Open"),
         (CUSTOM, VERB_LABEL, "ASCustomVerb0"))


def seed():
    story, raw = general_fixture()
    raw, custom = save_custom_verb(raw, None, VERB_LABEL, 8, 160)
    assert custom == "ASCustomVerb0"
    for label, variable in ((OPEN, "AntwortOeffnen"), (CUSTOM, "AntwortPruefen")):
        raw, cue = save_room_cue(raw, ROOM, None, label, scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable ändern",
                                   target_id="var:" + variable, amount=1)
    return story, raw


def verify(raw):
    cues = {cue.label: cue for cue in parse_document(raw).room_cues}
    for label, _, verb in CASES:
        assert cues[label].start_on_unhandled_action
        assert cues[label].unhandled_action_verb == verb


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    baseline, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, baseline, saved), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                for name, verb_label, _ in CASES:
                    select(page, "room-cue-select", name)
                    expect(page.get_by_role("textbox", name="Name des Hintergrundablaufs")).to_have_value(name)
                    trigger = page.locator("#room-cue-trigger").get_by_role("radio", name=LABEL, exact=True)
                    feedback = page.locator("#room-cue-feedback-verb [role=combobox]")
                    if width == 1440:
                        expect(page.locator("#room-cue-trigger").get_by_role("radio", name="Durch eine Interaktion")).to_be_checked()
                        expect(feedback).to_be_hidden()
                        page.locator("#room-cue-trigger label").filter(has_text=LABEL).click()
                        expect(feedback).to_be_visible()
                        select(page, "room-cue-feedback-verb", verb_label)
                        page.locator("#room-cue-save").click()
                        # A project download is also a persisted per-cue check,
                        # not just the dropdown's immediate local value.
                        expect(page.locator("#room-cue-status textarea")).to_have_value("Hintergrundablauf gespeichert.")
                        checkpoint = saved if name == CUSTOM else output / (name.replace(" ", "-") + ".studio.json")
                        download(page, "studio-project-save", "studio-project-download", checkpoint)
                        _, partial = parse_studio_project(checkpoint.read_text())
                        current = next(c for c in parse_document(partial).room_cues if c.label == name)
                        assert current.start_on_unhandled_action and current.unhandled_action_verb == next(
                            fallback for title, _, fallback in CASES if name == title)
                    expect(trigger).to_be_checked()
                    expect(feedback).to_have_value(verb_label)
                    rect = feedback.bounding_box()
                    assert rect and rect["x"] >= 0 and rect["x"] + rect["width"] <= width + 1
                if width == 430:
                    download(page, "studio-project-save", "studio-project-download", result)
                saved_story, saved_raw = parse_studio_project(result.read_text())
                assert saved_story == story
                verify(saved_raw)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == mobile.read_bytes()
    archive = (output / "430.zip").read_bytes()
    assert (output / "1440.zip").read_bytes() == archive
    (output / "fallback-by-verb-browser.json").write_text(json.dumps({
        "archive_sha256": sha256(archive).hexdigest(),
        "project_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    browser(Path(sys.argv[1]))
