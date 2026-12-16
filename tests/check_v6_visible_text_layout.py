"""Normal Studio text controls: layout, palette, independent defaults, exact export."""
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_visible_text_layout_fixture import ACTIONS, PANEL, ROOM, TEXT, observe, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"
ALIGNS = {None: "Standard", "left": "Linksbündig", "center": "Zentriert"}
COLOR = "native-action-target"


def verify(raw):
    [seq] = [row for row in parse_document(raw).interaction_sequences
             if (row.room, row.hotspot_id, row.verb) == (ROOM, PANEL, "Open")]
    assert [(s.action_kind, s.x, s.y, s.alignment, s.color_index) for s in seq.steps] == list(ACTIONS)
    assert all(s.text == TEXT for s in seq.steps)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    baseline, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "text-layout.studio.json", "desktop.zip", "adventure.zip")
    )
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, baseline, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, width == 430)
                select(page, "native-room", ROOM)
                select(page, "native-hotspot", PANEL)
                select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Open [sonst/immer]")
                picker = page.locator("#native-action-step-pick")
                for index, (_, _, _, align, slot) in enumerate(ACTIONS, 1):
                    box = picker.get_by_role("combobox")
                    box.click()
                    picker.get_by_role("option", name=re.compile(rf"^{index}\. ")).click()
                    expect(page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                           ).to_have_value(re.compile(rf"/ Schritt {index}$"))
                    alignment = page.locator("#native-raster-alignment").get_by_role("radio", name=ALIGNS[align], exact=True)
                    palette_name = "Standard" if slot is None else f"Palettenplatz {slot}"
                    field = page.locator("#" + COLOR).get_by_role("combobox")
                    if width == 1440 and slot is not None:
                        alignment.check()
                        select(page, COLOR, palette_name)
                        page.locator("#native-action-replace").click()
                    expect(alignment).to_be_checked()
                    expect(field).to_have_value(palette_name)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    verify(saved_raw)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify(bundle.read("project.json").decode())
        hashes = {path: sha256(bundle.read(path)).hexdigest() for path in LINKED}
    (output / "browser-visible-text-layout.json").write_text(json.dumps({
        "reopen_width": 430, "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def native(output):
    meta = json.loads((output / "browser-visible-text-layout.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "text-layout.studio.json", "desktop.zip"))
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"] and archive.read_bytes() == desktop.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    project = game / "project.json"
    room = next(row for row in parse_document(project.read_text()).rooms if row.name == ROOM)
    point = play_station(game, output / "visible-text", project, service_check_only=True,
                         service_observer=partial(observe, room.palette))
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", project)
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-visible-text-layout.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
