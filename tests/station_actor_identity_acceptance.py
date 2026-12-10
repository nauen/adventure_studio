"""Author a visible figure-name reveal, then exercise the exact v6 export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_project import ACTOR_RENAME_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ACTOR, OLD, NEW = "SpeakerRobot", "Wartungsroboter", "Technikerin"
ROOM, PANEL = "Service", "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # Start ahead of the reveal so the native route can also skip the wait.
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Warten", None, None, None, 4)
    raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Open", True)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ACTOR_RENAME_KIND,
                               ACTOR, None, None, None, subtitle=OLD)
    return story, raw


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    initial, saved = (output / name for name in ("initial.studio.json", "renamed.studio.json"))
    initial.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None

        def field(id):
            return page.locator(f"#{id} :is(input,textarea)").first

        def visit(path, width):
            nonlocal page
            if page:
                page.context.close()
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            expect.set_options(timeout=60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            native = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            overflow = page.get_by_role("button", name="More tabs", exact=True)
            expect(native.or_(overflow).first).to_be_visible()
            if native.is_visible():
                native.click()
            else:
                overflow.click()
                page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
            expect(native).to_have_attribute("aria-selected", "true")
            select(page, "native-room", ROOM)

        try:
            visit(initial, 1440)
            select(page, "native-hotspot", "StatusPanel")
            select(page, "native-action-verb", "Open")
            select(page, "native-action-kind", ACTOR_RENAME_KIND)
            select(page, "native-action-actor", OLD)
            field("native-action-subtitle").fill(NEW)
            page.locator("#native-action-add").click()
            expect(field("native-project-report")).to_have_value("Interaktionsablauf geändert und validiert")
            download(page, "studio-project-save", "studio-project-download", saved)
            actual_story, native = parse_studio_project(saved.read_text())
            expected = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_RENAME_KIND,
                                            ACTOR, None, None, None, subtitle=NEW)
            assert actual_story == story and parse_document(native) == parse_document(expected)
            download(page, "native-game-export-button", "native-game-export-file", output / "desktop.zip")
            visit(saved, 430)
            select(page, "native-condition-sequence", "Service / StatusPanel / Open [sonst/immer]")
            select(page, "native-action-step-pick", f"2. Figur {ACTOR}: Name „{NEW}“")
            expect(field("native-action-kind")).to_have_value(ACTOR_RENAME_KIND)
            expect(field("native-action-actor")).to_have_value(OLD)
            expect(field("native-action-subtitle")).to_have_value(NEW)
            download(page, "native-game-export-button", "native-game-export-file", output / "mobile.zip")
        except Exception:
            if page:
                page.screenshot(path=str(output / "chrome-at-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    exported = (output / "desktop.zip").read_bytes()
    assert exported == (output / "mobile.zip").read_bytes()
    (output / "browser-proof.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(exported).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    import os
    from subprocess import run
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_dialogue_probe import _click
    from adventure_studio.scumm_station_probe import PANELS, run as play_station

    meta = json.loads((output / "browser-proof.json").read_text())
    desktop, mobile = (output / p for p in ("desktop.zip", "mobile.zip"))
    assert meta["passed"] and sha256(desktop.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert desktop.read_bytes() == mobile.read_bytes()
    assert sha256((output / "renamed.studio.json").read_bytes()).hexdigest() == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(desktop) as files:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(files.read(name))

    def observe(folder, process):
        def xdo(*args):
            run(["xdotool", *map(str, args)], check=True, timeout=7)

        def screen():
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        robot, technician = (768, 422), (254, 324)
        def caption(point, witness=None):
            xdo("mousemove", *point)
            time.sleep(.28)
            frame = screen()
            if witness:
                frame.save(folder / (witness + ".png"))
            # The stock sentence is rendered above the verbs. Both targets
            # produce the exact same sentence when the new name is active.
            return frame.crop((206, 473, 812, 497)).tobytes()

        def apply(verb, pause=.2):
            _click(*verb)
            time.sleep(.16)
            _click(*PANELS["status"][2])
            time.sleep(pause)

        blank = caption((740, 330))
        original = caption(robot, "robot-before")
        reference = caption(technician, "technician-before")
        assert original != blank and reference not in (original, blank)
        def robot_dialogue(witness):
            _click(718, 437)  # reach the actor before choosing the original TalkTo
            time.sleep(4)
            # For a real Actor, the default right click selects TalkTo.
            xdo("mousemove", *robot)
            time.sleep(.35)
            region = (194, 184, 828, 471)
            baseline = screen().crop(region)
            xdo("click", 3)
            deadline = time.monotonic() + 8
            seen = set()
            while time.monotonic() < deadline:
                shot = screen()
                crop = shot.crop(region)
                delta = ImageChops.difference(baseline, crop).convert("L").point(lambda n: 255 if n > 46 else 0)
                # The cursor or independently animated actor cannot span a
                # 150-pixel row. Compare only the genuine newly drawn text.
                for y in range(delta.height):
                    row = delta.crop((0, y, delta.width, y + 1)).getbbox()
                    if row and row[2]-row[0] >= 150:
                        height = min(16, delta.height-y)
                        text = delta.crop((0, y, delta.width, y+height))
                        crop.save(folder / (witness + "-crop.png"))
                        shot.save(folder / (witness + ".png"))
                        return sha256(text.tobytes()).hexdigest()
                box = delta.getbbox()
                if box and tuple(n // 4 for n in box) not in seen and len(seen) < 12:
                    seen.add(tuple(n // 4 for n in box))
                    shot.save(folder / f"{witness}-sample-{len(seen)}.png")
                time.sleep(.05)
            shot.save(folder / (witness + "-missing.png"))
            raise AssertionError("Original robot dialogue not observed: " + witness)

        old_dialogue = robot_dialogue("robot-dialogue-before")
        time.sleep(4)
        _click(*PANELS["status"][2])  # reach the switch before issuing timed inputs
        time.sleep(4)
        apply((232, 534), 4.7)       # Open: wait fully, then reveal
        assert caption(robot, "robot-after-normal") == reference
        assert caption(technician, "technician-unchanged") == reference
        apply((232, 565), .55)       # Close: restore the old name
        assert caption(robot, "robot-reset") == original
        apply((232, 534), .65)
        xdo("key", "Escape")
        time.sleep(.9)
        assert caption(robot, "robot-after-escape") == reference
        # Save the new name via stock keyboard shortcuts, visibly undo it,
        # then load the original save without rewriting it.
        xdo("key", "alt+9")
        deadline = time.monotonic() + 8
        slots = []
        while time.monotonic() < deadline and not slots:
            slots = list(folder.glob("station-saves-*/tentacle.s09"))
            if not slots:
                time.sleep(.2)
        assert len(slots) == 1 and slots[0].stat().st_size > 0
        save_sha = sha256(slots[0].read_bytes()).hexdigest()
        apply((232, 565), .55)
        assert caption(robot, "robot-before-load") == original
        xdo("key", "ctrl+9")
        time.sleep(3)
        assert caption(robot, "robot-after-load") == reference
        assert sha256(slots[0].read_bytes()).hexdigest() == save_sha
        assert robot_dialogue("robot-dialogue-after") == old_dialogue
        return {"old_name_pixels": sha256(original).hexdigest(), "new_name_pixels": sha256(reference).hexdigest(),
                "dialogue_kept": True, "escape_kept_final_name": True, "name_restored_from_save": True,
                "quick_save_sha256": save_sha}

    observed = play_station(game, output / "native-identity", game / "project.json",
                            service_check_only=True, service_observer=observe)
    assert observed["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "native-proof.json").write_text(json.dumps({
        **meta, **observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
