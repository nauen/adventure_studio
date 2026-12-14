"""Reopen and play an interaction gated by the actually controlled figure."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, ACTOR = "Service", "SpeakerRobot"
TARGET = "Relay"
ACTION = f"{ROOM} / {TARGET} / Pull"
MARK = (250, 22, 276, 35)
COLOR = 7
LABEL = "Gesteuerte Figur ist Wartungsroboter"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", "Spielfigur wechseln",
                               ACTOR, None, None, None)
    raw = append_sequence_step(raw, ROOM, TARGET, "Pull", "Farbfläche im Spiel zeichnen",
                               None, None, None, COLOR, *MARK[:2], rectangle_corner=MARK[2:])
    return story, raw


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    story, raw = seed()
    source = output / "seed.studio.json"
    saved = output / "authored.studio.json"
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
                selected = f"{ACTION} [wenn Gesteuerte Figur ist {ACTOR}]"
                if width == 1440:
                    select(page, "native-condition-sequence", ACTION + " [sonst/immer]")
                    select(page, "native-condition-object", LABEL)
                    expect(page.locator("#native-condition-state input")).to_be_hidden()
                    page.locator("#native-condition-save").click()
                    expect(page.locator("#native-condition-sequence input")).to_have_value(selected)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    seq, = [s for s in parse_document(saved_raw).interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == (ROOM, TARGET, "Pull")]
                    assert (seq.condition_native.subject, seq.condition_native.kind,
                            seq.condition_native.want) == (ACTOR, "active-player", True)
                else:
                    select(page, "native-condition-sequence", selected)
                    expect(page.locator("#native-condition-object input")).to_have_value(LABEL)
                    expect(page.locator("#native-condition-state input")).to_be_hidden()
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        browser.close()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    from adventure_studio.scumm_launch import close_rgb
    from adventure_studio.scumm_station_probe import ACTORS, ITEMS, PANELS, _measure, run as play_station
    from adventure_studio.scumm_dialogue_probe import _walk_click
    from replay_station_cue_capture import VERBS
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure

    def witness(folder, process):
        region = (192 + 2 * MARK[0], 184 + 2 * MARK[1], 192 + 2 * MARK[2], 184 + 2 * MARK[3])
        active_rgb = next(r for r in project.rooms if r.name == ROOM).palette[COLOR]

        def press(name):
            # Mouse hover refreshes on a game tick; both clicks need time to
            # select the real visible verb and the real hotspot.
            center = PANELS["status"][2] if name == "Close" else ITEMS["relay"][2]
            for x, y in (VERBS[name], center):
                subprocess.run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.20",
                                "click", "1"], timeout=5, check=True)
            subprocess.run(["xdotool", "mousemove", "813", "232"], timeout=5, check=True)

        def display(active):
            def observe(image):
                highlight = _measure(image, region, active_rgb)[0]
                in_service = close_rgb(image.getpixel((208, 224)), (80, 105, 125), 8)
                return (in_service and (highlight >= 850 if active else highlight < 10),
                        dict(mark_pixels=highlight, service=in_service))
            return observe

        before = await_measure(folder, process, "original-player", display(False))
        press("Pull")
        time.sleep(1.5)
        rejected = await_measure(folder, process, "original-player-rejected", display(False))
        press("Close")
        time.sleep(2)
        _walk_click(644, 438)
        color, robot_region, start_x, _ = ACTORS["robot"]

        def commanded_robot(image):
            count, x = _measure(image, robot_region, color)
            return count >= 500 and x is not None and x < start_x - 20, {"robot_pixels": count, "robot_x": x}

        moved = await_measure(folder, process, "controlled-robot-walks", commanded_robot)
        press("Pull")
        accepted = await_measure(folder, process, "controlled-robot-accepted", display(True))
        return dict(before=before, original_player_rejected=rejected, controlled_robot=moved, robot_accepted=accepted)

    archive = output / "game-430.zip"
    game = extract(archive, output / "linked")
    project = parse_document((game / "project.json").read_text())
    assert next(actor for actor in project.actors if actor.id == ACTOR).room == ROOM
    with ZipFile(archive) as linked:
        binary = linked.read("tentacle.001").translate(bytes(i ^ 0x69 for i in range(256)))
        assert b"AS-DIAG " not in binary
    scene = play_station(game, output / "observation", game / "project.json", service_observer=witness,
                         service_check_only=True)
    assert scene["service_check_passed"]
    ends = play_station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "active-player-condition.json").write_text(json.dumps({
        "passed": True, **scene["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    if "--native" in sys.argv:
        native(output)
    else:
        browser(output)
