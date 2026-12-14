"""Normal actor-reset editor and byte-identical stock scenario, after UI binding."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_actor_approach_width import ACTOR_APPROACH_WIDTH_READ, ACTOR_APPROACH_WIDTH_SET
from adventure_studio.scumm_actor_reset import ACTOR_RESET_KIND, ACTOR_RESET_MODES, ActorResetStep
from adventure_studio.scumm_native_predicates import ACTOR_FACING
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, append_selected_sequence_step,
                                               duplicate_sequence_variant, sequence_steps,
                                               set_sequence_condition)
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import PANEL, ROOM, seed

ACTOR, WIDTH = "SpeakerTechnician", "ResetObservedWidth"
LINKED = "project.json", "tentacle.000", "tentacle.001"
CASES = (
    ("Open", "keep_heading", "E", 24, "AS_ACTOR_KEEP"),
    ("Close", "face_south", "S", 24, "AS_ACTOR_SOUTH"),
    ("Pull", "animation_roles", "E", 48, "AS_ACTOR_ROLES"),
)


def identity(verb):
    return f"{ROOM}|{PANEL}|{verb}"


def source():
    story, raw = seed()
    for verb, *_ in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ACTOR_APPROACH_WIDTH_SET,
                                   ACTOR, None, None, 48)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor drehen",
                                   ACTOR, None, None, None, direction="E")
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ACTOR_APPROACH_WIDTH_READ,
                                   ACTOR, None, f"var:{WIDTH}", None)
    # Independent existing conditions report what the authored action actually did.
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_ACTOR_BASELINE")
    base = identity("LookAt")
    for _, _, direction, value, marker in CASES:
        operand = f"native:{ACTOR_FACING}:{ACTOR}:{direction}"
        # Create a seed variant by width and direction using a single valid marker.
        # The following selected step is appended only to its matching variant.
        draft = duplicate_sequence_variant(raw, base, operand, 0,
                                           second_target=f"var:{WIDTH}", second_value=value)
        old = parse_document(raw).interaction_sequences
        new = parse_document(draft).interaction_sequences
        variant = next(item for item in new if item not in old)
        from adventure_studio.studio_sequences import _identity
        raw = append_selected_sequence_step(draft, _identity(variant), DEBUG_CHECKPOINT_KIND,
                                            None, None, None, None, subtitle=marker)
    return story, raw


def verify_model(raw):
    doc = parse_document(raw)
    for verb, mode, *_ in CASES:
        [seq] = [item for item in doc.interaction_sequences
                 if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        assert seq.steps[2] == ActorResetStep(ACTOR, mode)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "actor-reset.studio.json", "desktop.zip", "adventure.zip")
    )
    input_file.write_text(canonical_studio_project(story, raw))
    modes = {value: label for label, value in ACTOR_RESET_MODES}
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, input_file, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                for verb, mode, *_ in CASES:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    if width == 1440:
                        select(page, "native-action-step-pick", f"3. {sequence_steps(raw, identity(verb))[2]}")
                        expect(page.locator("#native-action-step-selection textarea")).to_have_value(re.compile(r"/ Schritt 3$"))
                        action = page.locator("#native-action-kind")
                        field = action.get_by_role("combobox")
                        field.click()
                        field.press("Control+a")
                        field.press_sequentially(ACTOR_RESET_KIND, delay=10)
                        action.get_by_role("option", name=ACTOR_RESET_KIND, exact=True).click()
                        select(page, "native-action-actor", ACTOR)
                        select(page, "native-action-target", modes[mode])
                        page.locator("#native-action-replace").click()
                    expect(report).to_have_value(re.compile(r"^3\. .*" + re.escape(modes[mode]), re.M))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    restored_story, restored = parse_studio_project(saved.read_text())
                    assert restored_story == story and parse_document(restored).rooms == parse_document(raw).rooms
                    verify_model(restored)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify_model(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-actor-reset.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageGrab

    log = output / "scummvm.log"
    marks = []
    panel = PANELS["status"][2]
    for verb, _, _, _, marker in CASES:
        click(VERBS[verb])
        click(panel)
        time.sleep(1.05)
        offset = log.stat().st_size
        marks.append(marker)
        for pos in ((310, 534), (360, 534)):
            # Use two confirmed glyph positions, not the space in the verb.
            # Only retry a missed click; a reached fallback is a real test failure.
            click(pos)
            ImageGrab.grab().save(output / f"{verb}-{pos[0]}-verb.png")
            click(panel)
            limit = time.monotonic() + 2.5
            while process.poll() is None and time.monotonic() < limit:
                tail = log.read_bytes()[offset:].decode(errors="replace")
                seen = re.findall(r"DEBUG: (AS_ACTOR_(?:KEEP|SOUTH|ROLES))", tail)
                if seen == [marker]:
                    break
                time.sleep(.10)
            else:
                if "AS_ACTOR_BASELINE" in tail:
                    raise AssertionError((marker, tail))
                continue
            break
        else:
            ImageGrab.grab().save(output / f"{verb}-native-failure.png")
            raise AssertionError((marker, log.read_bytes()[offset:].decode(errors="replace")[-2500:]))
    return {"guard_markers": marks}


def native(output):
    meta = json.loads((output / "browser-actor-reset.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "actor-reset.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "actor-reset", game / "project.json",
                         service_check_only=True, service_observer=observe, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-actor-reset.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))



