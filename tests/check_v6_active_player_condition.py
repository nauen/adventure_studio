"""Reopen and play an interaction gated by the actually controlled figure."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, ACTOR = "Service", "SpeakerPilot"
ACTION = f"{ROOM} / StatusPanel / Pull"
LABEL = "Gesteuerte Figur ist Pilotin"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, "AlarmPanel", "Pull", "Actor-Raumtransfer mit Z-Clipping",
                               ACTOR, None, ROOM, 0, 180, 130)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Close", "Spielfigur wechseln",
                               ACTOR, None, None, None)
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
                            if (s.room, s.hotspot_id, s.verb) == (ROOM, "StatusPanel", "Pull")]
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
    from adventure_studio.scumm_station_probe import PANELS, PILOT_RGB, _measure, run as play_station
    from adventure_studio.scumm_dialogue_probe import _click
    from replay_station_cue_capture import VERBS
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure, pull

    def witness(folder, process):
        active_rgb, region, center = PANELS["status"]
        def display(active, pilot_here):
            def observe(image):
                highlight = _measure(image, region, active_rgb)[0]
                cover = _measure(image, region, (60, 220, 90))[0]
                pilot = _measure(image, (192, 390, 832, 488), PILOT_RGB)[0]
                in_service = close_rgb(image.getpixel((208, 224)), (80, 105, 125), 8)
                return (in_service and (highlight >= 512 and cover < 10 if active else highlight < 10 and cover >= 40)
                        and (pilot >= 250 if pilot_here else pilot < 100),
                        dict(highlight=highlight, cover=cover, pilot=pilot, service=in_service))
            return observe

        before = await_measure(folder, process, "original-player", display(False, False))
        pull(PANELS["alarm"][2])
        await_measure(folder, process, "pilot-in-room", display(False, True))
        pull(center)
        time.sleep(1.5)
        rejected = await_measure(folder, process, "present-but-not-controlled", display(False, True))
        _click(*VERBS["Close"])
        _click(*center)
        pull(center)
        accepted = await_measure(folder, process, "controlled-pilot-accepted", display(True, True))
        return dict(before=before, original_rejected_with_pilot_present=rejected, pilot_accepted=accepted)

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
