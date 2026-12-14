"""Normal authoring of a condition on an NPC's actual named room."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, ACTOR, DESTINATION = "Service", "SpeakerRobot", "Control"
ACTION = f"{ROOM} / StatusPanel / Pull"
LABEL = "Nativer Actor-Aufenthalt: SpeakerRobot"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, "AlarmPanel", "Pull", "Actor-Raumtransfer mit Z-Clipping",
                               ACTOR, None, DESTINATION, 0, 200, 105)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Pull", "Objektzustand setzen",
                               None, None, "StatusPanel", 0)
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
                selected = f"{ACTION} [wenn Actor {ACTOR} im Raum {DESTINATION}]"
                if width == 1440:
                    select(page, "native-condition-sequence", ACTION + " [sonst/immer]")
                    select(page, "native-condition-object", LABEL)
                    select(page, "native-condition-box", DESTINATION)
                    number = page.locator("#native-condition-state input")
                    number.fill("1")
                    number.press("Tab")
                    page.locator("#native-condition-save").click()
                    expect(page.locator("#native-condition-sequence input")).to_have_value(selected)
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    seq, = [s for s in parse_document(saved_raw).interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == (ROOM, "StatusPanel", "Pull")]
                    assert (seq.condition_native.subject, seq.condition_native.target_room,
                            seq.condition_native.want) == (ACTOR, DESTINATION, True)
                else:
                    select(page, "native-condition-sequence", selected)
                    expect(page.locator("#native-condition-object input")).to_have_value(LABEL)
                    expect(page.locator("#native-condition-box input")).to_have_value(DESTINATION)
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
    from adventure_studio.scumm_station_probe import ACTORS, PANELS, _measure, run as play_station
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure, pull

    def witness(folder, process):
        active_rgb, region, center = PANELS["status"]
        robot_rgb, robot_region, _, _ = ACTORS["robot"]

        def display(active, robot_here):
            def observe(image):
                highlight = _measure(image, region, active_rgb)[0]
                cover = _measure(image, region, (60, 220, 90))[0]
                robot = _measure(image, robot_region, robot_rgb)[0]
                in_service = close_rgb(image.getpixel((208, 224)), (80, 105, 125), 8)
                return (in_service and (highlight >= 512 and cover < 10 if active else highlight < 10 and cover >= 40)
                        and (robot >= 500 if robot_here else robot < 10),
                        dict(highlight=highlight, cover=cover, robot=robot, service=in_service))
            return observe

        before = await_measure(folder, process, "named-before", display(False, True))
        pull(center)
        time.sleep(1.5)
        wrong_room = await_measure(folder, process, "named-wrong-room", display(False, True))
        pull(PANELS["alarm"][2])
        transferred = await_measure(folder, process, "named-transferred", display(False, False))
        pull(center)
        other_room = await_measure(folder, process, "named-condition-met", display(True, False))
        return dict(before=before, wrong_room_rejected=wrong_room, transferred=transferred, other_room_accepted=other_room)

    archive = output / "game-430.zip"
    game = extract(archive, output / "linked")
    with ZipFile(archive) as linked:
        binary = linked.read("tentacle.001").translate(bytes(i ^ 0x69 for i in range(256)))
        assert b"AS-DIAG " not in binary
    scene = play_station(game, output / "observation", game / "project.json", service_observer=witness,
                         service_check_only=True)
    assert scene["service_check_passed"]
    ends = play_station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "named-actor-room.json").write_text(json.dumps({
        "passed": True, **scene["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    browser(output)
    native(output)
