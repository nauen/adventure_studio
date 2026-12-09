"""Save and clear a normal walking behavior; export both versions in the Studio."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import set_actor_talk_cue, set_actor_walk_cue
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, edit_room_cue_action, save_room_cue,
    set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_station_v6_costume_preload import LINKED
from test_native_actor_behavior_baseline import ACTOR, walk_witness_route

ROOM, WALK, TALK = "Service", "Lauf erkannt", "Sprechablauf beibehalten"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    original = parse_document(compose_story_project(story, raw)).interaction_sequences
    assert not any((s.room, s.hotspot_id, s.verb) in
                   tuple((ROOM, "StatusPanel", verb) for verb in ("Pull", "Close", "Open")) for s in original)
    raw, walk = save_room_cue(raw, ROOM, None, WALK, scope="game")
    raw, talk = save_room_cue(raw, ROOM, None, TALK, scope="game")
    for cue, value in ((walk, "ActorWalkWitness"), (talk, "ActorTalkWitness")):
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable setzen",
                                   target_id=f"var:{value}", amount=1)
    raw = set_actor_talk_cue(raw, ACTOR, talk)
    raw = walk_witness_route(raw)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Spielvariable setzen",
                               None, None, "var:ActorWalkWitness", 0)
    for value, x, label in ((0, 38, "NO WALK"), (1, 202, "WALK DETECTED")):
        raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", "Raummeldung anzeigen",
                                   None, None, None, None, x=x, y=22, subtitle=label)
        raw = set_sequence_condition(raw, f"{ROOM}|StatusPanel|Close", "var:ActorWalkWitness", value)
    raw = compose_story_project(story, raw)
    assert all(seq in parse_document(raw).interaction_sequences for seq in original)
    return story, raw, walk


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, saved, cleared = (output / name for name in
                              ("seed.studio.json", "walk.studio.json", "cleared.studio.json"))
    story, raw, walk = seed()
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
                select(page, "native-placement-actor", ACTOR)
                walk_field = page.locator("#native-walk-cue").get_by_role("combobox")
                talk_field = page.locator("#native-talk-cue").get_by_role("combobox")
                report = page.locator("#native-project-report :is(textarea,input)").first
                expect(talk_field).to_have_value(f"{TALK} ({ROOM})")
                title = f"{WALK} ({ROOM})"
                if width == 1440:
                    select(page, "native-walk-cue", title)
                    page.locator("#native-walk-cue-save").click()
                    expect(report).to_have_value("Laufverhalten gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                expect(walk_field).to_have_value(title)
                archive = output / ("desktop.zip" if width == 1440 else "adventure.zip")
                download(page, "native-game-export-button", "native-game-export-file", archive)
                if width == 430:
                    select(page, "native-walk-cue", "Kein Ablauf")
                    page.locator("#native-walk-cue-save").click()
                    expect(report).to_have_value("Laufverhalten gespeichert.")
                    expect(talk_field).to_have_value(f"{TALK} ({ROOM})")
                    download(page, "studio-project-save", "studio-project-download", cleared)
                    download(page, "native-game-export-button", "native-game-export-file", output / "cleared.zip")
            except Exception:
                page.screenshot(path=str(output / f"walk-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()

    assert (output / "desktop.zip").read_bytes() == (output / "adventure.zip").read_bytes()
    variants = {}
    for scenario, studio, archive, expected in (
        ("active", saved, output / "adventure.zip", set_actor_walk_cue(raw, ACTOR, walk)),
        ("cleared", cleared, output / "cleared.zip", raw),
    ):
        expected = parse_document(expected)
        saved_story, saved_raw = parse_studio_project(studio.read_text())
        assert saved_story == story and parse_document(saved_raw) == expected
        with ZipFile(archive) as linked:
            assert parse_document(linked.read("project.json").decode()) == expected
            linked_hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
        variants[scenario] = {"archive_sha256": sha256(archive.read_bytes()).hexdigest(),
                              "saved_sha256": sha256(studio.read_bytes()).hexdigest(),
                              "linked_sha256": linked_hashes}
    (output / "browser-walk-report.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "variants": variants,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
