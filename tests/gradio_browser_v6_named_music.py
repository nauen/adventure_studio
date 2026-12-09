"""Author a named music layer in the normal Studio, then reopen and export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import MUSIC_LEVEL_KIND, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, append_selected_sequence_step,
                                               compose_story_project, import_room_music,
                                               set_sequence_skippable)
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select
from station_named_music_pcm import LAYER, THEME, midi_track

ROOM, BASE, EXTRA = "Service", "ServiceTheme", "SceneLayer"
STEPS = (("StatusPanel", "Close", "Musik starten", None, None, "Musik starten"),
         ("StatusPanel", "LookAt", MUSIC_LEVEL_KIND, 40, 0, "Musiklautstärke auf 40 % (0 s)"),
         ("StatusPanel", "Pull", "Musik stoppen", None, None, "Musik stoppen"),
         ("AlarmPanel", "Close", "Musik starten", None, None, "Musik starten"))
COLORS = ("#d5a74a", "#75a438", "#498dd1", "#bb579d")
ESCAPE_LAST = "#9c6eb9"


def fixture(directory):
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), directory))
    a = directory / "theme.mid"
    a.write_bytes(midi_track(THEME, 0))
    raw = import_room_music(raw, ROOM, BASE, a, assign=False)
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Raumfarbe setzen", None, None, None, 9,
                               subtitle="#57ad9e")
    raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Musik starten", None, None, BASE, None)
    for (panel, verb, _, _, _, _), tint in zip(STEPS, COLORS, strict=True):
        raw = append_sequence_step(raw, ROOM, panel, verb, "Raumfarbe setzen", None, None, None, 9, subtitle=tint)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed, save, archive = (output / name for name in ("seed.studio.json", "saved.studio.json", "adventure.zip"))
    seed.write_text(canonical_studio_project(story, raw))
    layer = output / "layer.mid"
    layer.write_bytes(midi_track(LAYER, 2))
    expected = import_room_music(raw, ROOM, EXTRA, layer, assign=False)
    for panel, verb, kind, value, seconds, _ in STEPS:
        expected = append_selected_sequence_step(expected, f"{ROOM}|{panel}|{verb}", kind,
                                                  None, None, EXTRA, value, x=seconds)
    escape = f"{ROOM}|AlarmPanel|Close"
    expected = append_selected_sequence_step(expected, escape, "Warten", None, None, None, 5)
    expected = append_selected_sequence_step(expected, escape, "Musik stoppen", None, None, EXTRA, None)
    expected = append_selected_sequence_step(expected, escape, "Raumfarbe setzen",
                                              None, None, None, 9, subtitle=ESCAPE_LAST)
    expected = set_sequence_skippable(expected, escape, True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        try:
            for width, source in ((1440, seed), (430, save)):
                if page is not None:
                    page.context.close()
                page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                expect.set_options(timeout=60000)
                for host in ("fonts.googleapis.com","fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                open_project(page, source, width == 430)

                def choose(panel, verb):
                    select(page, "native-hotspot", panel)
                    select(page, "native-condition-sequence", f"{ROOM} / {panel} / {verb} [sonst/immer]")
                    # The selector's own text updates before the server has
                    # atomically loaded the chosen interaction's step form.
                    expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                        re.compile(rf"^{ROOM} / {panel} / {verb} / Schritt [1-9][0-9]*$"))

                def number(control, value):
                    field = page.locator(f"#native-action-{control} input")
                    field.fill(str(value))
                    field.press("Tab")
                    expect(field).to_have_value(str(value))

                def add():
                    page.locator("#native-action-add-selected").click()

                def choose_layer():
                    control = page.locator("#native-action-target").get_by_role("combobox")
                    expect(control).to_have_accessible_name("Musikstück")
                    select(page, "native-action-target", f"Musikstück: {EXTRA}")

                if width == 1440:
                    page.get_by_role("textbox", name="Musik-ID", exact=True).fill(EXTRA)
                    page.locator("#native-music-file input[type=file]").set_input_files(str(layer))
                    page.locator("#native-music-layer").click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        re.compile(f"MIDI {EXTRA} als auswählbares Musikstück gespeichert"))
                    for panel, verb, kind, value, seconds, caption in STEPS:
                        choose(panel, verb)
                        select(page, "native-action-kind", kind)
                        choose_layer()
                        if value is not None:
                            number("amount", value)
                            number("x", seconds)
                        add()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(f"{caption}: {EXTRA}")))
                    select(page, "native-action-kind", "Warten")
                    number("amount", 5)
                    add()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(r"Warten: 5 s"))
                    select(page, "native-action-kind", "Musik stoppen")
                    choose_layer()
                    add()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(f"Musik stoppen: {EXTRA}"))
                    select(page, "native-action-kind", "Raumfarbe setzen")
                    number("amount", 9)
                    text_field = page.locator("#native-action-subtitle :is(textarea,input)").first
                    text_field.fill(ESCAPE_LAST)
                    text_field.press("Tab")
                    add()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(ESCAPE_LAST[1:]))
                    # Client-side checking is not a storage acknowledgement.
                    skip = page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)
                    skip.check()
                    page.get_by_role("button", name="Skip-Einstellung speichern", exact=True).click()
                    expect(page.locator("#native-project-report :is(textarea,input)").first).to_have_value(
                        "Escape-Überspringen gespeichert")
                    expect(skip).to_be_checked()
                    download(page, "studio-project-save", "studio-project-download", save)
                    actual_story, actual = parse_studio_project(save.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                else:
                    for panel, verb, kind, value, seconds, caption in STEPS:
                        choose(panel, verb)
                        picker = page.locator("#native-action-step-pick")
                        combo = picker.get_by_role("combobox")
                        pattern = re.compile(re.escape(f"{caption}: {EXTRA}"))
                        if not pattern.search(combo.input_value()):
                            combo.click()
                            picker.get_by_role("option", name=pattern).click()
                        expect(page.locator("#native-action-target [role=combobox]")).to_have_value(f"Musikstück: {EXTRA}")
                        if value is not None:
                            expect(page.locator("#native-action-amount input")).to_have_value("40")
                            expect(page.locator("#native-action-x input")).to_have_value("0")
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
    (output / "chrome-named-music.json").write_text(json.dumps({
        "passed": True, "fresh_reopen_width": 430, "saved_sha256": sha256(save.read_bytes()).hexdigest(),
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


def reexport(previous, output):
    """Reuse authentic saved authoring evidence when only the compiler path changed."""
    import shutil
    prior = json.loads((previous / "chrome-named-music.json").read_bytes())
    original = previous / "saved.studio.json"
    assert prior["passed"] and prior["fresh_reopen_width"] == 430
    assert sha256(original.read_bytes()).hexdigest() == prior["saved_sha256"]
    assert sha256((previous / "adventure.zip").read_bytes()).hexdigest() == prior["archive_sha256"]
    output.mkdir(parents=True, exist_ok=True)
    for name in ("seed.studio.json", "saved.studio.json", "layer.mid"):
        shutil.copyfile(previous / name, output / name)
    archive = output / "adventure.zip"
    story, raw = parse_studio_project(original.read_text())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 430, "height": 900}, accept_downloads=True)
        page.set_default_timeout(60000)
        expect.set_options(timeout=60000)
        for host in ("fonts.googleapis.com","fonts.gstatic.com"):
            page.route(f"https://{host}/**", lambda route: route.abort())
        try:
            open_project(page, original, True)
            select(page, "native-hotspot", "AlarmPanel")
            select(page, "native-condition-sequence", f"{ROOM} / AlarmPanel / Close [sonst/immer]")
            expect(page.locator("#native-action-step-selection :is(textarea,input)").first).to_have_value(
                re.compile(r"^Service / AlarmPanel / Close / Schritt [1-9][0-9]*$"))
            expect(page.get_by_role("checkbox", name="Mit Escape überspringbar", exact=True)).to_be_checked()
            download(page, "native-game-export-button", "native-game-export-file", archive)
        except Exception:
            page.screenshot(path=str(output / "chrome-reexport-failure.png"), timeout=10000)
            raise
        finally:
            browser.close()
    with ZipFile(archive) as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, raw))
        files = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "chrome-named-music.json").write_text(json.dumps({
        "passed": True, "fresh_reopen_width": 430, "saved_sha256": prior["saved_sha256"],
        "previous_archive_sha256": prior["archive_sha256"],
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--reexport":
        reexport(Path(sys.argv[3]), Path(sys.argv[1]))
    else:
        run(Path(sys.argv[1]))
