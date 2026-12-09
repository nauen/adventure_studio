"""Author the native cue in the visible editor and export from a fresh mobile reopen."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_music_queue import QUEUE_MUSIC_KIND
from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (_identity, append_sequence_step, compose_story_project,
                                               duplicate_sequence_variant, import_room_music,
                                               modify_sequence_step, replace_sequence_step,
                                               set_sequence_skippable)
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_music_status import READ_KEY, STATUS_KEY, TARGET, setup
from gradio_browser_v6_named_score import ROOM, MAIN, LAYER
from station_music_marker_fixture import marker_score

QUEUE_KEY = ROOM, "StatusPanel", "Close"
BEAT = 12
PENDING, CONFIRMED, FOREIGN = "#a86e19", "#c7488a", "#82d1f6"
DISTRACTOR = "ForeignScore"


def fixture(directory):
    story, raw = setup(directory)
    document = parse_document(raw)
    decoy = marker_score(0, native=False, beat=4, note=65, channel=0)
    raw = canonical_json(replace(document, music_assets=tuple(
        replace(a, midi=decoy) if a.id == MAIN else a for a in document.music_assets)))
    foreign = directory / "other.mid"
    foreign.write_bytes(marker_score(0, beat=3, note=60, channel=1))
    raw = import_room_music(raw, ROOM, DISTRACTOR, foreign, assign=False)

    raw = replace_sequence_step(raw, "|".join(QUEUE_KEY), 0, "Raumfarbe setzen", None, None, None, 9, subtitle=CONFIRMED)
    raw = replace_sequence_step(raw, "|".join(QUEUE_KEY), 1, "Warten", None, None, None, 2)
    raw = set_sequence_skippable(raw, "|".join(QUEUE_KEY), True)
    raw = replace_sequence_step(raw, f"{ROOM}|AlarmPanel|Open", 0, "Musik starten", None, None, DISTRACTOR, None)
    raw = replace_sequence_step(raw, f"{ROOM}|AlarmPanel|Open", 1, "Raumfarbe setzen", None, None, None, 9, subtitle=FOREIGN)
    raw = modify_sequence_step(raw, "|".join(STATUS_KEY), 1, "Entfernen")
    raw = set_sequence_skippable(raw, "|".join(STATUS_KEY), False)
    raw = append_sequence_step(raw, *STATUS_KEY, MUSIC_STATUS_VALUE_KIND, LAYER, None, TARGET, None)

    choices = lambda doc: (q for q in doc.interaction_sequences if
                           (q.room, q.hotspot_id, q.verb) == READ_KEY)
    zero = next(q for q in choices(parse_document(raw)) if q.has_condition and q.condition_state == 0)
    raw = duplicate_sequence_variant(raw, _identity(zero), TARGET, 2)
    two = next(q for q in choices(parse_document(raw)) if q.has_condition and q.condition_state == 2)
    raw = replace_sequence_step(raw, _identity(two), 0, "Raumfarbe setzen", None, None, None, 9, subtitle=PENDING)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    expected = append_sequence_step(raw, *QUEUE_KEY, QUEUE_MUSIC_KIND, MAIN, None, LAYER, BEAT)
    summary = re.compile(re.escape(f"{QUEUE_MUSIC_KIND}: {MAIN}, Schlag {BEAT} → {LAYER}"))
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
                select(page, "native-hotspot", QUEUE_KEY[1])
                select(page, "native-condition-sequence", f"{ROOM} / StatusPanel / Close [sonst/immer]")
                expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                    re.compile(rf"^{ROOM} / StatusPanel / Close / Schritt [1-9][0-9]*$"))
                if width == 1440:
                    select(page, "native-action-kind", QUEUE_MUSIC_KIND)
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_accessible_name("Stück, das den Schlag vorgibt")
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_accessible_name("Zu startendes Musikstück")
                    select(page, "native-action-actor", MAIN)
                    select(page, "native-action-target", LAYER)
                    beat = page.locator("#native-action-amount input")
                    beat.fill(str(BEAT))
                    beat.press("Tab")
                    page.locator("#native-action-add-selected").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(summary)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    picker = page.locator("#native-action-step-pick")
                    box = picker.get_by_role("combobox")
                    if not summary.search(box.input_value()):
                        box.click()
                        picker.get_by_role("option", name=summary).click()
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(MAIN)
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value(LAYER)
                    expect(page.locator("#native-action-amount input")).to_have_value(str(BEAT))
                    expect(page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)).to_be_checked()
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
