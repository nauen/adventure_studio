"""One author transfer for a linked room's graphics, depth, and walking layout."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from examples.build_station import EXAMPLE, author_project
from station_assigned_walkbox_fixture_contract import prepare

ROOM = "Service"
BUTTON, FILE = "native-export-room-environment-save", "native-export-room-environment-file"


def service(doc):
    return next(room for room in doc.rooms if room.name == ROOM)


def fixture(output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    original = parse_document(raw)
    target = service(original)
    assert target.zplanes and len(target.walkboxes) == 1
    w, h = target.geometry.room_width, target.geometry.room_height
    altered = replace(target, pixels=bytes([0]) * (w * h), authored_background=True,
                      zplanes=tuple(replace(mask, pixels=bytes(w * h)) for mask in target.zplanes))
    blank = canonical_json(replace(original, rooms=tuple(
        altered if room is target else room for room in original.rooms)))
    donor = prepare(raw)
    for name, value in (("donor", donor), ("target", blank)):
        (output / f"{name}.studio.json").write_text(canonical_studio_project(story, value))
    return story, parse_document(donor), parse_document(blank)


def verify(saved, story, donor, target):
    actual_story, native = parse_studio_project(saved.read_text())
    actual = parse_document(native)
    after, wanted, old = map(service, (actual, donor, target))
    assert actual_story == story
    assert (after.pixels, after.zplanes) == (wanted.pixels, wanted.zplanes)
    assert after.palette[:len(wanted.palette)] == wanted.palette  # Native PALS also carries padded slots.
    assert [b.corners for b in after.walkboxes] == [b.corners for b in wanted.walkboxes]
    assert [b.mask for b in after.walkboxes] == [b.mask for b in wanted.walkboxes]
    assert after.box_routes == wanted.box_routes
    assert (after.hotspots, after.use_rules, after.talk_rules) == (old.hotspots, old.use_rules, old.talk_rules)
    assert actual.interaction_sequences == target.interaction_sequences
    assert tuple(r for r in actual.rooms if r.name != ROOM) == tuple(r for r in target.rooms if r.name != ROOM)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, donor, target = fixture(output)
    saved, phone = output / "saved.studio.json", output / "phone.studio.json"
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start in ((1440, output / "donor.studio.json"), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                if width == 1440:
                    download(page, "native-game-export-button", "native-game-export-file", output / "donor.zip")
                    open_project(page, output / "target.studio.json", False)
                page.locator("#native-export-inspect-source input[type=file]").set_input_files(str(output / "donor.zip"))
                page.locator("#native-export-inspect").click()
                expect(page.locator("#native-export-inspect-status textarea")).to_have_value(re.compile("donor.zip: 5 Räume"))
                select(page, "native-export-inspect-room", "Raum 4")
                package = output / f"environment-{width}.zip"
                download(page, BUTTON, FILE, package)
                with ZipFile(package) as archive:
                    assert archive.namelist() == ["hintergrund.png", "ZP01.png", "laufbereiche.box"]
                if width == 1440:
                    select(page, "native-room", ROOM)
                    page.locator("#native-room-environment-file input[type=file]").set_input_files(str(package))
                    page.locator("#native-room-environment-preview").click()
                    expect(page.locator("#native-room-environment-status textarea")).to_have_value(
                        re.compile("1 Tiefenmasken, 2 Laufbereiche"))
                    page.locator("#native-room-environment-apply").click()
                    expect(page.locator("#native-room-environment-status textarea")).to_have_value(
                        "Geprüfte Raumumgebung übernommen.")
                result = saved if width == 1440 else phone
                download(page, "studio-project-save", "studio-project-download", result)
                verify(result, story, donor, target)
                download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == phone.read_bytes()
    assert (output / "environment-1440.zip").read_bytes() == (output / "environment-430.zip").read_bytes()
    assert (output / "game-1440.zip").read_bytes() == (output / "game-430.zip").read_bytes()


def native(output):
    from adventure_studio.scumm_station_probe import run as station
    from check_v6_named_native_inspection import extract

    def native_parts(archive):
        wanted = {"RMIM", "PALS", "BOXD", "BOXM", "SCAL"}
        found = {row.tag: row.data for row in inspect_export(archive)
                 if row.in_room and row.room == 4 and row.tag in wanted}
        assert set(found) == wanted
        return found

    archive = output / "game-430.zip"
    assert archive.read_bytes() == (output / "game-1440.zip").read_bytes()
    assert native_parts(archive) == native_parts(output / "donor.zip")
    game = extract(archive, output / "game")
    witness = station(game, output / "native", game / "project.json")
    assert witness["passed"] and witness["native_both_endings_same_visible_consequence"]
    assert witness["native_checkpoint_unchanged"]
    (output / "room-environment.json").write_text(json.dumps({
        "same_native_parts": list(native_parts(archive)), "both_endings_passed": True,
        "checkpoint_unchanged": True, "export_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
