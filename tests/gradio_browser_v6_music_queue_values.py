"""Author all three native pending-music observations in the regular Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_music_queue import (
    CLEAR_MUSIC_QUEUE_KIND, MUSIC_QUEUE_QUERIES, MUSIC_QUEUE_VALUE_KIND, QUEUE_MUSIC_KIND,
    plan_queued_music,
)
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    _identity, append_sequence_step, compose_story_project, modify_sequence_step,
    replace_sequence_step, set_sequence_condition, set_sequence_skippable,
)
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_music_status import READ_KEY, STATUS_KEY
from gradio_browser_v6_named_score import ROOM, MAIN, LAYER
from gradio_browser_v6_queued_music import (
    QUEUE_KEY, CONFIRMED, DISTRACTOR, fixture as queued_fixture,
)
from station_music_resource_oracle import source_ids

CANCEL_KEY = ROOM, "AlarmPanel", "Close"
DESTINATIONS = ("Playback", "NextScore", "NextMarker")
FIRST_BEAT, SECOND_BEAT = 12, 18
# From the previous linked Station 7 fixture with the same music symbols.
# The export oracle below checks these numerals against the actual DSOU/SOUN.
SOURCES = {MAIN: 1, DISTRACTOR: 2}
MARKERS = {(MAIN, FIRST_BEAT): 0, (DISTRACTOR, SECOND_BEAT): 1}
READINGS = {
    0: (-1, 255, "#76ce30"),
    2: (SOURCES[MAIN], MARKERS[MAIN, FIRST_BEAT], "#a86e19"),
    1: (SOURCES[DISTRACTOR], MARKERS[DISTRACTOR, SECOND_BEAT], "#53bd1e"),
}
CLEARED = "#9d3dc5"
FIELDS = [(label, dest) for (label, _), dest in zip(MUSIC_QUEUE_QUERIES.values(), DESTINATIONS, strict=True)]


def fixture(directory):
    story, raw = queued_fixture(directory)
    queue = "|".join(QUEUE_KEY)
    raw = set_sequence_skippable(raw, queue, False)
    raw = replace_sequence_step(raw, queue, 1, QUEUE_MUSIC_KIND, MAIN, None, LAYER, FIRST_BEAT)
    raw = append_sequence_step(raw, *QUEUE_KEY, QUEUE_MUSIC_KIND, DISTRACTOR, None, LAYER, SECOND_BEAT)
    clear = "|".join(CANCEL_KEY)
    raw = replace_sequence_step(raw, clear, 0, CLEAR_MUSIC_QUEUE_KIND, None, None, None, None)
    raw = replace_sequence_step(raw, clear, 1, "Raumfarbe setzen", None, None, None, 9, subtitle=CLEARED)
    raw = set_sequence_skippable(raw, clear, False)
    raw = modify_sequence_step(raw, "|".join(STATUS_KEY), 1, "Entfernen")
    for destination in DESTINATIONS:
        raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Spielvariable setzen",
                                   None, None, "var:" + destination, -77)
    for count, (source, marker, color) in READINGS.items():
        current = next(s for s in parse_document(raw).interaction_sequences
                       if (s.room, s.hotspot_id, s.verb) == READ_KEY and s.has_condition
                       and s.condition_state == count)
        raw = replace_sequence_step(raw, _identity(current), 0,
                                    "Raumfarbe setzen", None, None, None, 9, subtitle=color)
        raw = set_sequence_condition(raw, _identity(current), "var:Playback", count,
                                     second_target="var:NextScore", second_value=source,
                                     additional_conditions=(("and", "var:NextMarker", "==", marker),))
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    expected = raw
    for label, destination in FIELDS:
        expected = append_sequence_step(expected, *STATUS_KEY, MUSIC_QUEUE_VALUE_KIND,
                                        label, None, "var:" + destination, None)

    def summary(label, destination):
        return re.compile(re.escape(f"{MUSIC_QUEUE_VALUE_KIND}: {label} → {destination}"))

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
                    select(page, "native-action-kind", MUSIC_QUEUE_VALUE_KIND)
                    expect(page.locator("#native-action-actor [role=combobox]")).to_have_accessible_name(
                        "Welche Vormerkungsinformation?")
                    for label, destination in FIELDS:
                        select(page, "native-action-actor", label)
                        select(page, "native-action-target", f"Variable: {destination}")
                        page.locator("#native-action-add-selected").click()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(summary(label, destination))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    picker = page.locator("#native-action-step-pick")
                    box = picker.get_by_role("combobox")
                    for label, destination in reversed(FIELDS):
                        caption = summary(label, destination)
                        if not caption.search(box.input_value()):
                            box.click()
                            picker.get_by_role("option", name=caption).click()
                        expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(MUSIC_QUEUE_VALUE_KIND)
                        expect(page.locator("#native-action-actor [role=combobox]")).to_have_value(label)
                        expect(page.locator("#native-action-target [role=combobox]")).to_have_value(
                            f"Variable: {destination}")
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
    authored = parse_document(parse_studio_project(saved.read_text())[1])
    markers, _ = plan_queued_music(authored.interaction_sequences, authored.music_assets)
    assert source_ids(saved, archive, SOURCES) == SOURCES
    assert {key: markers[key] for key in MARKERS} == MARKERS
    (output / "chrome-named-score.json").write_text(json.dumps({
        "passed": True, "fresh_reopen_width": 430, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
