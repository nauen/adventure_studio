"""Author two actions that follow the current player rather than a fixed actor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import VoiceLineStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import THOUGHT_KIND, append_sequence_step
from check_v6_player_switch import seed

ROOM, OBJECT, VERB = "Airlock", "WindowPanel", "Pull"
THOUGHT, SPEECH = "Check the hatch.", "Ready at the panel."
KINDS = ((THOUGHT_KIND, THOUGHT, f"Gedanke (Spielfigur): {THOUGHT}"),
         ("Gesprochene Zeile", SPEECH, f"Sprachzeile ohne VOC (Ego): {SPEECH}"))
NAMES = ("tentacle.000", "tentacle.001", "project.json")


def signature(path):
    return sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    story, raw = seed()
    # Reuse the previously verified player switch, not a new switch test.
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close",
                               "Spielfigur wechseln", "SpeakerPilot", None, None, None)
    source, saved = (output / name for name in ("seed.studio.json", "speaker.studio.json"))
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
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", OBJECT)
                steps = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", VERB)
                    for index, (kind, text, summary) in enumerate(KINDS, 1):
                        choose_action(page, kind)
                        # This option stores None, so Gradio renders its input
                        # empty after selection. Verify the resulting action
                        # and manifest instead of the transient input text.
                        actor = page.locator("#native-action-actor")
                        actor.get_by_role("combobox").click()
                        actor.get_by_role("option", name="Spielfigur", exact=True).click()
                        subtitle = page.locator("#native-action-subtitle textarea")
                        expect(subtitle).to_be_visible()
                        subtitle.fill(text)
                        page.locator("#native-action-add").click()
                        expect(steps).to_have_value(re.compile(rf"^{index}\. {re.escape(summary)}$", re.M))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {OBJECT} / {VERB} [sonst/immer]")
                for i, (_, _, summary) in enumerate(KINDS, 1):
                    expect(steps).to_have_value(re.compile(rf"^{i}\. {re.escape(summary)}$", re.M))
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    saved_story, saved_raw = parse_studio_project(saved.read_text())
    assert saved_story == story
    expected = (VoiceLineStep(None, THOUGHT, thought=True), VoiceLineStep(None, SPEECH))

    def verify(raw):
        doc = parse_document(raw)
        sequence, = (seq for seq in doc.interaction_sequences
                     if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, OBJECT, VERB))
        assert sequence.steps == expected, sequence.steps

    verify(saved_raw)
    game = output / "game-430.zip"
    assert signature(game) == signature(output / "game-1440.zip")
    with ZipFile(game) as linked:
        verify(linked.read("project.json").decode())
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in NAMES}
    (output / "browser-current-speaker.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": signature(game),
        "saved_sha256": signature(saved),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    browser(output)
