"""Normal editor code snapshots in the exact desktop/mobile stock export."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_glyph_code_copy import CAPTION_COPY_KIND, CopyGlyphCodeStep, GlyphCodeSource
from adventure_studio.scumm_live_caption import CAPTION_APPLY_KIND, CAPTION_SET_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_grid, save_state_list
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import CAPTION, PANEL, ROOM, VERB, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"
CASES = (
    ("Open", "Werteliste: Signalcode", GlyphCodeSource("List1")),
    ("Close", "Wertetabelle: Archivbrett · Zeile 2", GlyphCodeSource("Grid1", 2)),
    ("Pull", "Werteliste: Ungültiger Code", GlyphCodeSource("List2")),
)


def source():
    story, raw = seed()
    raw, a = save_state_list(raw, None, "Signalcode", [65, 66, 49, 52], byte_storage=True)
    raw, b = save_state_grid(raw, None, "Archivbrett", [[90, 90, 90, 90], [65, 66, 0, 67]], byte_storage=True)
    raw, c = save_state_list(raw, None, "Ungültiger Code", [65, 255, 67, 68], byte_storage=True)
    assert (a, b, c) == ("List1", "Grid1", "List2")
    for verb, label in (("Open", "AB14"), ("Close", "AB"), ("Pull", "AB54")):
        raw = append_sequence_step(raw, ROOM, "AlarmPanel", verb, CAPTION_SET_KIND,
                                   None, None, CAPTION, None, subtitle=label)
        raw = append_sequence_step(raw, ROOM, "AlarmPanel", verb, CAPTION_APPLY_KIND,
                                   CAPTION, None, "verb:" + VERB, None)
    for verb, *_ in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, CAPTION_APPLY_KIND,
                                   CAPTION, None, "verb:" + VERB, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Spielvariable setzen",
                               None, None, "var:cell:List1:3", 53)
    return story, raw


def verify_model(raw):
    doc = parse_document(raw)
    for verb, _, expected in CASES:
        [seq] = [item for item in doc.interaction_sequences
                 if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        assert seq.steps[0] == CopyGlyphCodeStep(expected, CAPTION)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    input_file, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "glyph-code.studio.json", "desktop.zip", "adventure.zip")
    )
    input_file.write_text(canonical_studio_project(story, raw))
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
                for verb, label, _ in CASES:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    if width == 1440:
                        expect(page.locator("#native-action-step-selection textarea")).to_have_value(re.compile(r"/ Schritt 1$"))
                        action = page.locator("#native-action-kind")
                        field = action.get_by_role("combobox")
                        field.click()
                        field.press("Control+a")
                        field.press_sequentially(CAPTION_COPY_KIND, delay=10)
                        action.get_by_role("option", name=CAPTION_COPY_KIND, exact=True).click()
                        select(page, "native-action-actor", label)
                        select(page, "native-action-target", CAPTION)
                        page.locator("#native-action-replace").click()
                    expect(report).to_have_value(re.compile(r"^1\. Textwert " + CAPTION + r" aus .* übernehmen", re.M))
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
    (output / "browser-glyph-code.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import Image, ImageChops, ImageGrab

    def read(label):
        assert process.poll() is None
        image = ImageGrab.grab().convert("RGB")
        image.save(output / f"{label}-screen.png")
        area = image.crop((210, 576, 287, 584))
        plain = Image.new("RGB", area.size, image.getpixel((300, 576)))
        return ImageChops.difference(area, plain).convert("L").point(lambda n: 255 if n > 8 else 0)

    def act(verb, label, panel="status"):
        click((310, 534) if verb == "LookAt" else VERBS[verb])
        click(PANELS[panel][2])
        time.sleep(1.7)
        return read(label)

    def delta(a, b):
        return ImageChops.difference(a, b).histogram()[255]

    a = act("Open", "reference-AB14", "alarm")
    b = act("Close", "reference-AB", "alarm")
    c = act("Pull", "reference-AB54", "alarm")
    assert min(delta(a, b), delta(a, c), delta(b, c)) >= 15, "Reference glyphs are not distinct"
    values = (
        delta(act("Open", "full-code-AB14"), a),
        delta(act("Close", "selected-row-AB"), b),
        delta(act("Pull", "bad-code-keeps-AB"), b),
        delta(act("LookAt", "mutation-keeps-snapshot-AB"), b),
        delta(act("Open", "fresh-snapshot-AB54"), c),
    )
    assert max(values) < 10, values
    return {"text_matches_authored_literal_controls": True, "glyph_pixel_deltas": values}


def native(output):
    meta = json.loads((output / "browser-glyph-code.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "glyph-code.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "glyph-code", game / "project.json",
                         service_check_only=True, service_observer=observe, engine_debug=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-glyph-code.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
