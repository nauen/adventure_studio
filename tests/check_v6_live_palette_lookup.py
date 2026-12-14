"""Use the ordinary palette query after moving a color between live slots."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_palette_lookup import PALETTE_LOOKUP_KIND, SamplePaletteColorStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_live_palette_lookup_scenario import CONTROL, INDICES, PANEL, QUERY, ROOM, TARGET, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"
RGB = tuple(bytes.fromhex(TARGET[1:]))
DESCRIPTION = f"Passender Palettenplatz für {TARGET} → {QUERY}"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_value(raw):
    [sequence] = [seq for seq in parse_document(raw).interaction_sequences
                  if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Pull")]
    assert sequence.steps == (SamplePaletteColorStep(QUERY, RGB),), sequence.steps


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    source, saved, desktop, mobile = (output / name for name in
                                     ("seed.studio.json", "palette.studio.json", "desktop.zip", "adventure.zip"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, source, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Pull")
                    picker = page.locator("#native-action-kind [role=combobox]")
                    picker.click()
                    picker.fill(PALETTE_LOOKUP_KIND)
                    page.locator("#native-action-kind").get_by_role(
                        "option", name=PALETTE_LOOKUP_KIND, exact=True).click()
                    expect(page.locator("#native-action-target input").first).to_have_accessible_name("Zielwert")
                    select(page, "native-action-target", f"Variable: {QUERY}")
                    picker_color = page.locator("#native-palette-query-color")
                    swatch = picker_color.get_by_role("button", name="Suchfarbe", exact=True)
                    swatch.click()
                    color = picker_color.get_by_role("textbox")
                    color.fill(TARGET)
                    color.press("Tab")
                    expect(swatch).to_have_css("background-color", f"rgb({', '.join(map(str, RGB))})")
                    swatch.click()  # Close the editor without changing the saved selection.
                    page.locator("#native-action-add").click()
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Pull [sonst/immer]")
                    picker_color = page.locator("#native-palette-query-color")
                    swatch = picker_color.get_by_role("button", name="Suchfarbe", exact=True)
                    expect(swatch).to_have_css("background-color", f"rgb({', '.join(map(str, RGB))})")
                    swatch.click()
                    expect(picker_color.get_by_role("textbox")).to_have_value(TARGET)
                    rect = swatch.bounding_box()
                    assert rect and 0 <= rect["x"] and rect["x"] + rect["width"] <= 431, rect
                expect(report).to_have_value(re.compile(re.escape(DESCRIPTION), re.IGNORECASE))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_native = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    assert parse_document(saved_native).rooms == parse_document(raw).rooms
                    check_value(saved_native)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert digest(desktop) == digest(mobile)
    with ZipFile(mobile) as bundle:
        check_value(bundle.read("project.json").decode())
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in LINKED}
    (output / "browser-palette-lookup.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": digest(mobile),
        "saved_sha256": digest(saved), "rgb": RGB,
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS, close_rgb
    from replay_station_cue_capture import VERBS

    box = (416, 274, 810, 346)

    def screen():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def picture():
        return screen().crop(box)

    def changes(before, current):
        return sum(ImageChops.difference(before, current).convert("L").histogram()[35:])

    def act(verb):
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15",
                        "mousedown", "1", "sleep", ".15", "mouseup", "1", "sleep", ".23"]
        run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def await_frame(label, ready):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            current = picture()
            if ready(current):
                return current
            time.sleep(.04)
        picture().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    results = []
    for iteration, (verb, index) in enumerate(zip(("Open", "Close", "Open"), (*INDICES, INDICES[0]))):
        act(verb)
        # Background index 9 is visible along the top of Service. Prove the
        # exact requested mutation executed before triggering the lookup.
        expected = tuple(bytes.fromhex((TARGET if index == 9 else CONTROL)[1:]))
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and not close_rgb(screen().getpixel((400, 192)), expected, 8):
            time.sleep(.04)
        frame = screen()
        frame.save(output / f"slot9-{iteration}-screen.png")
        assert close_rgb(frame.getpixel((400, 192)), expected, 8), (index, frame.getpixel((400, 192)))
        before = frame.crop(box)
        act("Pull")  # The single UI-authored query; the swap just reset the variable to 999.
        screen().save(output / f"query-{iteration}-screen.png")
        act("LookAt")  # The reference's ordinary conditional reveal checks the query result.
        visible = await_frame(f"match-{iteration}-{index}", lambda current: changes(before, current) >= 100)
        visible.save(output / f"match-{iteration}-{index}.png")
        await_frame(f"match-{iteration}-dismissed", lambda current: changes(before, current) < 20)
        results.append(visible)
    assert changes(results[0], results[1]) >= 100 and changes(results[0], results[2]) < 20
    return {"lookup_sequence": [*INDICES, INDICES[0]], "same_again_after_restore": True}


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-palette-lookup.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "palette.studio.json", "desktop.zip"))
    assert digest(archive) == digest(desktop) == meta["archive_sha256"]
    assert digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    watch = play_station(game, output / "palette-lookup", game / "project.json",
                         service_check_only=True, service_observer=observe)
    assert watch["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-palette-lookup.json").write_text(json.dumps({
        **meta, **watch["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
