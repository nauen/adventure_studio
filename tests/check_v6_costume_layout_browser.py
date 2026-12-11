"""Normal Studio import, precise image edit and desktop/mobile game export."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_assets import _indexed_bmp
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import add_actor, add_recovered_costume, set_actor_initial_animation
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select

NAME = "WiederverwendeteMaske"
ACTOR = "Maskenprobe"
ROOM = "Service"
FRONT, REAR = "Bild0_0", "Bild1_0"
X, Y = 220, 125


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def author(station, original, out):
    source, saved = (out / n for n in ("station.studio.json", "layout.studio.json"))
    costume, palette = (out / n for n in ("fixture.cost", "source-palette.bmp"))
    with ZipFile(station) as archive:
        source.write_bytes(archive.read("station-existing.studio.json"))
    with ZipFile(original) as archive:
        costume.write_bytes(archive.read("both/fixture.cost"))
        indexed = read_costume_palette(archive.read("both/Pilot_Body.bmp"))
        palette.write_bytes(_indexed_bmp(1, 1, bytes(1), ((0, 0, 0),)*16 + indexed))
    assert digest(costume) == "22d7378a8b2d2125b094743bd8b8358d212f32882d373a372f6773f655973a84"
    story, raw = parse_studio_project(source.read_text())
    service = next(room for room in parse_document(raw).rooms if room.name == ROOM)
    # The original Service room's mask extends through world x=191.
    # Prove the whole anticipated pose is placed clear of the mask.
    for plane in service.zplanes:
        for y in range(Y - 8, Y + 8):
            row = y * service.geometry.room_width
            assert not any(plane.pixels[row + X - 18:row + X + 10]), (plane.index, y)
    untouched = parse_document(add_recovered_costume(raw, NAME, str(costume), str(palette))).costumes[-1]
    expected_frames = tuple(replace(f, offset_x=f.offset_x+4) if f.id == FRONT else f
                            for f in untouched.frames)
    expected = replace(untouched, frames=expected_frames)

    expect.set_options(timeout=60000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            report = page.locator("#native-project-report :is(textarea,input)").first
            val = lambda name: page.locator(f"#native-costume-layout-{name} input").first
            try:
                open_project(page, path, width == 430)
                if width == 1440:
                    page.locator("#native-costume-view-source input[type=file]").set_input_files(str(costume))
                    page.locator("#native-costume-view-palette input[type=file]").set_input_files(str(palette))
                    page.locator("#native-costume-recovery-name :is(input,textarea)").first.fill(NAME)
                    page.locator("#native-costume-recovery-save").click()
                    expect(report).to_have_value("Actor-/Costume-Daten geändert und validiert")
                select(page, "native-costume-select", NAME)
                select(page, "native-costume-layout-frame", REAR)
                expect(val("mirror")).to_be_checked()
                expect(val("next-x")).to_have_value("6")
                expect(val("next-y")).to_have_value("3")
                select(page, "native-costume-layout-frame", FRONT)
                expect(val("next-x")).to_have_value("0")
                expect(val("x")).to_have_value("-1" if width == 1440 else "3")
                if width == 1440:
                    val("x").fill("3")
                    page.locator("#native-costume-layout-save").click()
                    expect(report).to_have_value(f"Bildposition für {FRONT} gespeichert.")
                    select(page, "native-room", ROOM)
                    page.get_by_role("textbox", name="Actor-ID", exact=True).fill(ACTOR)
                    page.get_by_role("textbox", name="Anzeigename", exact=True).fill(ACTOR)
                    page.get_by_role("spinbutton", name="Position X", exact=True).fill(str(X))
                    page.get_by_role("spinbutton", name="Position Y", exact=True).fill(str(Y))
                    page.get_by_role("combobox", name="Blickrichtung", exact=True).click()
                    page.get_by_role("option", name="W", exact=True).click()
                    page.get_by_role("button", name="Actor im gewählten Raum anlegen", exact=True).click()
                    expect(report).to_have_value("Actor-/Costume-Daten geändert und validiert")
                    # Explicitly switch between two figures. Adding a figure also
                    # refreshes the form; do not treat that transient value as
                    # already having selected the correct animation list.
                    select(page, "native-action-actor", "SpeakerTechnician")
                    select(page, "native-action-actor", ACTOR)
                    selected = page.locator("#native-action-actor [role=combobox]")
                    initial = page.get_by_role("combobox", name="Startanimation des ausgewählten Actors", exact=True)
                    expect(selected).to_have_value(ACTOR)
                    initial.click()
                    options = page.get_by_role("listbox").get_by_role("option")
                    expect(options).to_have_count(2)
                    menu = page.get_by_role("listbox")
                    expect(menu.get_by_role("option", name="Keine Startanimation", exact=True)).to_be_visible()
                    menu.get_by_role("option", name="walk", exact=True).click()
                    expect(selected).to_have_value(ACTOR)
                    expect(initial).to_have_value("walk")
                    page.get_by_role("button", name="Startanimation speichern", exact=True).click()
                    expect(report).to_have_value("Actor-/Costume-Daten geändert und validiert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story
                    baseline = parse_document(raw)
                    with_copy = replace(baseline, costumes=(*baseline.costumes, expected))
                    target = add_actor(canonical_json(with_copy), ACTOR, NAME, ROOM, X, Y, "W", ACTOR)
                    target = set_actor_initial_animation(target, ACTOR, "walk")
                    assert parse_document(saved_raw) == parse_document(target)
                download(page, "native-game-export-button", "native-game-export-file", out / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(out / f"chrome-{width}-failure.png"), timeout=10000)
                (out / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()


def verify(out):
    desktop, mobile = (out / f"game-{width}.zip" for width in (1440, 430))
    assert desktop.read_bytes() == mobile.read_bytes()
    target = []
    for row in inspect_export(mobile):
        if row.tag != "COST" or row.data[15] & 0x80:
            continue
        if costume_animation_slots(row.data) != (8, 10):
            continue
        for direction in (8, 10):
            tracks = sorted(read_costume_tracks(row.data, direction), key=lambda t: t.limb)
            if [(t.limb, len(t.commands)) for t in tracks] != [(0, 1), (1, 1)]:
                break
            front, rear = (read_costume_picture(row.data, t.limb, t.commands[0]) for t in tracks)
            if (front.x, front.y, front.advance_x, front.advance_y) != (3, -3, 0, 0):
                break
            if (rear.x, rear.y, rear.advance_x, rear.advance_y) != (-4, -4, 6, -3):
                break
        else:
            target.append(row.key)
    assert len(target) == 1, target
    with ZipFile(mobile) as linked:
        hashes = {key: sha256(linked.read(key)).hexdigest() for key in ("tentacle.000", "tentacle.001")}
    (out / "layout-browser.json").write_text(json.dumps({
        "passed": True, "browser_desktop_mobile_identical": True,
        "archive_sha256": digest(mobile), "linked_sha256": hashes, "costume": target[0],
        "mirror_west": True, "rear_advance": [6, -3], "front_anchor": [3, -3],
    }, indent=2) + "\n")


if __name__ == "__main__":
    result = Path(sys.argv[3])
    result.mkdir(parents=True, exist_ok=True)
    author(Path(sys.argv[1]), Path(sys.argv[2]), result)
    verify(result)
