"""Author the global pending-music cancellation in the regular Studio."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_music_queue import CLEAR_MUSIC_QUEUE_KIND, QUEUE_MUSIC_KIND
from adventure_studio.scumm_project import MUSIC_STATUS_VALUE_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (_identity, append_sequence_step, compose_story_project,
                                               duplicate_sequence_variant, replace_sequence_step,
                                               set_sequence_condition, set_sequence_skippable)
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_music_status import READ_KEY, STATUS_KEY, TARGET, ONE, ZERO
from gradio_browser_v6_named_score import ROOM, MAIN, LAYER
from gradio_browser_v6_queued_music import (QUEUE_KEY, PENDING, CONFIRMED, FOREIGN,
                                          DISTRACTOR, fixture as queued_fixture)

CANCEL_KEY = ROOM, "AlarmPanel", "Close"
SECOND = "var:SecondPlayback"
REQUEUE_BEAT = 18
CLEARING, ONE_PENDING = "#9d3dc5", "#53bd1e"


def fixture(directory):
    story, raw = queued_fixture(directory)
    queue = "|".join(QUEUE_KEY)
    raw = replace_sequence_step(raw, queue, 1, QUEUE_MUSIC_KIND, MAIN, None, LAYER, 12)
    raw = append_sequence_step(raw, *QUEUE_KEY, QUEUE_MUSIC_KIND, MAIN, None, DISTRACTOR, 14)
    raw = set_sequence_skippable(raw, queue, False)
    clear = "|".join(CANCEL_KEY)
    raw = replace_sequence_step(raw, clear, 0, "Raumfarbe setzen", None, None, None, 9, subtitle=CLEARING)
    raw = replace_sequence_step(raw, clear, 1, "Warten", None, None, None, 2)
    raw = set_sequence_skippable(raw, clear, True)
    requeue = f"{ROOM}|AlarmPanel|Open"
    raw = replace_sequence_step(raw, requeue, 0, QUEUE_MUSIC_KIND, MAIN, None, LAYER, REQUEUE_BEAT)
    raw = append_sequence_step(raw, *STATUS_KEY, MUSIC_STATUS_VALUE_KIND, DISTRACTOR, None, SECOND, None)

    def variant(raw, value, second=None):
        return next(q for q in parse_document(raw).interaction_sequences
                    if (q.room, q.hotspot_id, q.verb) == READ_KEY and q.has_condition
                    and q.condition_state == value and q.condition_second_value == second)
    def guard(raw, value, second):
        return set_sequence_condition(raw, _identity(variant(raw, value)), TARGET, value,
                                      second_target=SECOND, second_value=second)
    for value, second in ((0, 0), (1, 0), (2, 2)):
        raw = guard(raw, value, second)
    raw = duplicate_sequence_variant(raw, _identity(variant(raw, 2, 2)), TARGET, 2,
                                     second_target=SECOND, second_value=0)
    raw = replace_sequence_step(raw, _identity(variant(raw, 2, 0)), 0,
                                "Raumfarbe setzen", None, None, None, 9, subtitle=ONE_PENDING)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    expected = append_sequence_step(raw, *CANCEL_KEY, CLEAR_MUSIC_QUEUE_KIND, None, None, None, None)
    label = re.compile(re.escape(CLEAR_MUSIC_QUEUE_KIND))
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
                select(page, "native-hotspot", CANCEL_KEY[1])
                select(page, "native-condition-sequence", f"{ROOM} / AlarmPanel / Close [sonst/immer]")
                expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                    re.compile(rf"^{ROOM} / AlarmPanel / Close / Schritt [1-9][0-9]*$"))
                if width == 1440:
                    select(page, "native-action-kind", CLEAR_MUSIC_QUEUE_KIND)
                    expect(page.locator("#native-action-target input")).to_be_hidden()
                    expect(page.locator("#native-action-actor input")).to_be_hidden()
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
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(CLEAR_MUSIC_QUEUE_KIND)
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
