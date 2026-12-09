"""Author a selected music status measurement, reopen it and export its exact game."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (_identity, append_sequence_step, compose_story_project,
                                               duplicate_sequence_variant, replace_sequence_step,
                                               set_sequence_condition, set_sequence_skippable)
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_named_score import ROOM, LAYER, fixture
from station_named_score_observer import FINISHED

TARGET = "var:Playback"
STATUS_KEY = ROOM, "StatusPanel", "Pull"
READ_KEY = ROOM, "StatusPanel", "LookAt"
ZERO, ONE, OTHER = "#76ce30", "#624bd8", "#db9146"


def setup(directory):
    story, raw = fixture(directory)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Spielvariable setzen", None, None, TARGET, -1)
    raw = append_sequence_step(raw, *STATUS_KEY, "Warten", None, None, None, 2)
    raw = append_sequence_step(raw, *STATUS_KEY, "Raumfarbe setzen", None, None, None, 9, subtitle=FINISHED)
    raw = set_sequence_skippable(raw, "|".join(STATUS_KEY), True)
    read = "|".join(READ_KEY)
    raw = replace_sequence_step(raw, read, 0, "Raumfarbe setzen", None, None, None, 9, subtitle=ZERO)
    raw = set_sequence_condition(raw, read, TARGET, 0)
    zero = next(s for s in parse_document(raw).interaction_sequences
                if s.room == ROOM and s.hotspot_id == READ_KEY[1] and s.verb == READ_KEY[2])

    raw = duplicate_sequence_variant(raw, _identity(zero), TARGET, 1)
    one = next(s for s in parse_document(raw).interaction_sequences
               if s.room == ROOM and s.hotspot_id == READ_KEY[1] and s.verb == READ_KEY[2]
               and s.condition_state == 1)
    raw = replace_sequence_step(raw, _identity(one), 0, "Raumfarbe setzen", None, None, None, 9, subtitle=ONE)
    raw = append_sequence_step(raw, *READ_KEY, "Raumfarbe setzen", None, None, None, 9, subtitle=OTHER)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        story, raw = setup(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    expected = append_sequence_step(raw, *STATUS_KEY, MUSIC_STATUS_VALUE_KIND, LAYER, None, TARGET, None)
    label = re.compile(re.escape(f"{MUSIC_STATUS_VALUE_KIND}: {LAYER} → Playback"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width, source in ((1440, seed), (430, saved)):
                if page is not None:
                    page.context.close()
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, source, width == 430)
                select(page, "native-hotspot", STATUS_KEY[1])
                select(page, "native-condition-sequence", f"{ROOM} / StatusPanel / Pull [sonst/immer]")
                expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                    re.compile(rf"^{ROOM} / StatusPanel / Pull / Schritt [1-9][0-9]*$"))
                if width == 1440:
                    select(page, "native-action-kind", MUSIC_STATUS_VALUE_KIND)
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_accessible_name("Musikstück")
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_accessible_name(re.compile(r"2 = wartet"))
                    select(page, "native-action-actor", LAYER)
                    select(page, "native-action-target", "Variable: Playback")
                    page.locator("#native-action-add-selected").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(label)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    picker = page.locator("#native-action-step-pick")
                    box = picker.get_by_role("combobox")
                    if not label.search(box.input_value()):
                        box.click()
                        picker.get_by_role("option", name=label).click()
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(LAYER)
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value("Variable: Playback")
                    download(page, "native-game-export-button", "native-game-export-file", archive)
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "chrome-named-score.json").write_text(json.dumps({
        "passed": True, "fresh_reopen_width": 430, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
