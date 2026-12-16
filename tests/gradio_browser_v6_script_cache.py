"""Author the normal gamewide script cache path and export it after mobile reopening."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import DelayStep, RoomCueStep, SoundEffectStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, SCRIPT_CACHE_LABELS, append_sequence_step, edit_room_cue_action, save_room_cue, set_sequence_condition,
)
from gradio_browser_v6_costume_preload import download, open_project, select
from test_v6_room_preload import ROOM, HOTSPOT, VERB
from test_v6_sound_retention_fixture import PRESSURE, retention_fixture

LABEL = "Cacheprobe"
LOCAL = "Nur hier"
CHOICE = LABEL + " (spielweit)"
CUE_TONE = "RetentionSignal"


def seed_project(save):
    with TemporaryDirectory() as work:
        source, _ = retention_fixture(Path(work))
    story, raw = parse_studio_project(source)
    raw, cue = save_room_cue(raw, ROOM, None, LABEL, scope="game")
    raw, local = save_room_cue(raw, ROOM, None, LOCAL)
    raw = edit_room_cue_action(raw, ROOM, local, "steps", "append", kind="Warten", amount=1)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                               kind="Spielvariable setzen", target_id="var:CacheProof", amount=1)
    raw = append_sequence_step(raw, ROOM, HOTSPOT, "Open", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, HOTSPOT, "LookAt", "Sound starten", None, None, CUE_TONE, None)
    raw = set_sequence_condition(raw, f"{ROOM}|{HOTSPOT}|LookAt", "var:CacheProof", 1)
    save.write_text(canonical_studio_project(story, raw))
    return cue


def actions(cue):
    return (
        RoomCueStep(cue, "load"), RoomCueStep(cue, "lock"), DelayStep(7),
        SoundEffectStep(PRESSURE[0], "load"),
        RoomCueStep(cue, "unlock"), RoomCueStep(cue, "nuke"), DelayStep(7),
        SoundEffectStep(PRESSURE[1], "load"),
    )


def verify(raw, cue):
    doc = parse_document(raw)
    seq, = (seq for seq in doc.interaction_sequences if
            (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, VERB))
    assert seq.steps == actions(cue)
    start, = (seq for seq in doc.interaction_sequences if
              (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, "Open"))
    assert start.steps == (RoomCueStep(cue, "start"),)


def choose_action(page, name):
    menu = page.locator("#native-action-kind")
    field = menu.get_by_role("combobox")
    if field.input_value() != name:
        field.click()
        field.fill(name)
        field.press("ArrowDown")  # The keyboard handler applies the search filter.
        menu.get_by_role("option", name=name, exact=True).click()
    expect(field).to_have_value(name)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, archive = (output / name for name in ("seed.studio.json", "script-cache.studio.json", "adventure.zip"))
    cue = seed_project(seed)
    story, original = parse_studio_project(seed.read_text())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, seed), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                select(page, "native-hotspot", HOTSPOT)
                listing = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", VERB)
                    for index, step in enumerate(actions(cue), 1):
                        if isinstance(step, RoomCueStep):
                            name = SCRIPT_CACHE_LABELS[step.operation]
                            choose_action(page, name)
                            radio = page.locator("#native-action-cue")
                            expect(radio.get_by_role("radio", name=CHOICE, exact=True)).to_be_visible()
                            expect(radio.get_by_role("radio", name=LOCAL, exact=True)).to_have_count(0)
                            radio.get_by_role("radio", name=CHOICE, exact=True).check()
                        elif isinstance(step, DelayStep):
                            choose_action(page, "Warten")
                            amount = page.locator("#native-action-amount input")
                            expect(amount).to_be_visible()
                            amount.fill(str(step.seconds))
                            amount.press("Tab")
                        else:
                            choose_action(page, "Sound vorladen")
                            select(page, "native-action-target", f"Sound: {step.sound_id}")
                        page.locator("#native-action-add" if index == 1 else "#native-action-add-selected").click()
                        expect(listing).to_have_value(re.compile(rf"^{index}\. ", re.M))
                select(page, "native-condition-sequence", f"{ROOM} / {HOTSPOT} / {VERB} [sonst/immer]")
                for name in SCRIPT_CACHE_LABELS.values():
                    expect(listing).to_have_value(re.compile(re.escape(name)))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(original).rooms
                    verify(native, cue)
                else:
                    download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    with ZipFile(archive) as linked:
        verify(linked.read("project.json").decode(), cue)
        names = ("tentacle.000", "tentacle.001", "project.json")
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in names}
    (output / "browser-script-cache-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
