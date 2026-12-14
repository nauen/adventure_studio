"""Author the optional cursor-cycle mode and replay the same linked Station 7."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, close_rgb, run as play_station
from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download

COLORS = {"LookAt": (250, 48, 96), "Open": (48, 250, 240), "neutral": (39, 49, 62)}


def seed(path):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb in ("LookAt", "Open"):
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Raumfarbe setzen",
                                   None, None, None, 9, subtitle="#%02x%02x%02x" % COLORS[verb])
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Push", VERB_PRESENTATION_KIND,
                               None, None, "verb:Open", "disabled")
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Push", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#%02x%02x%02x" % COLORS["neutral"])
    path.write_text(canonical_studio_project(story, raw))


def author(output):
    output.mkdir(parents=True, exist_ok=True)
    seed_path, saved, desktop, mobile = (output / name for name in
                                         ("seed.studio.json", "station-cursor-cycle.studio.json",
                                          "adventure.zip", "mobile.zip"))
    seed(seed_path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, archive in ((1440, seed_path, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(start))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                expect(page.get_by_role("tab", name="Projektübersicht", exact=True)).to_have_attribute("aria-selected", "true")
                picker = page.locator("#studio-cursor-action-order")
                field = picker.get_by_role("combobox")
                if width == 1440:
                    for label in ("Ansehen", "Öffnen"):
                        choice = picker.get_by_role("option", name=label, exact=True)
                        if not choice.is_visible():
                            field.click()
                        expect(choice).to_be_visible()
                        choice.click()
                    page.locator("#studio-cursor-action-save").click()
                    expect(page.locator("#studio-cursor-action-status textarea")).to_have_value("Zeiger-Aktionen gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    expect(picker).to_contain_text("Ansehen")
                    expect(picker).to_contain_text("Öffnen")
                    dims = picker.bounding_box()
                    assert dims and dims["x"] + dims["width"] <= width + 1
                tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if tab.is_visible():
                    tab.click()
                else:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                expect(tab).to_have_attribute("aria-selected", "true")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"cursor-mode-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    _, saved_native = parse_studio_project(saved.read_text())
    assert parse_document(saved_native).cursor_action_order == ("LookAt", "Open")
    with ZipFile(desktop) as linked:
        assert parse_document(linked.read("project.json").decode()).cursor_action_order == ("LookAt", "Open")
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-cursor-mode.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "archive_sha256": sha256(desktop.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "mobile_identical": True,
    }, indent=2) + "\n")


def observe(output, process):
    def click_at(point, button=1):
        assert process.poll() is None
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)
        time.sleep(.15)
        subprocess.run(["xdotool", "click", str(button)], check=True, timeout=5)
        time.sleep(.12)

    def await_color(key, selected):
        deadline = time.monotonic() + 8
        point = (400, 192)
        while time.monotonic() < deadline:
            seen = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            actual = seen.getpixel(point)
            if close_rgb(actual, COLORS[selected], 12):
                seen.save(output / (key + ".png"))
                return actual
            time.sleep(.05)
        raise AssertionError(f"Expected {selected} for {key}, saw pixel {actual}")

    scene = PANELS["status"][2]
    click_at((337, 534))  # Existing action strip chooses Look at.
    click_at(scene)
    initial = await_color("toolbar-look", "LookAt")
    click_at(scene, 3)
    still = await_color("right-does-not-execute", "LookAt")
    click_at(scene)
    first = await_color("right-then-left-opens", "Open")
    click_at(scene, 3)
    click_at(scene)
    second = await_color("next-cycle-looks", "LookAt")
    # Push uses the existing normal verb availability action to disable Open.
    click_at((404, 534))
    click_at(scene)
    disabled = await_color("disable-open", "neutral")
    click_at((337, 534))  # Ensure LookAt is selected before attempting to cycle.
    click_at(scene, 3)  # Open is next in the order but is now disabled.
    click_at(scene)
    skipped = await_color("skips-disabled-open", "LookAt")
    assert initial == still == second == skipped and first != second and disabled != skipped
    return {"strip": initial, "right_only_preserved": still, "cycle_open": first, "cycle_look": second,
            "disabled_marker": disabled, "skips_disabled_open": skipped}


def native(output):
    report = json.loads((output / "browser-cursor-mode.json").read_text())
    game = output / "game"
    game.mkdir(exist_ok=True)
    archive = output / "adventure.zip"
    assert report["passed"] and report["mobile_identical"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    assert archive.read_bytes() == (output / "mobile.zip").read_bytes()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest() for name in
            ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    checked = play_station(game, output / "cursor-mode", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert checked["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-cursor-mode.json").write_text(json.dumps({
        **report, "cursor_witness": checked["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"author": author, "native": native}[sys.argv[1]](Path(sys.argv[2]))
