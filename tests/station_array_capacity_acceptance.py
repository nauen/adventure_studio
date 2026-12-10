"""Extend a large legitimate puzzle project through the ordinary list editor."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_station_probe import run as play_station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from probe_v6_linker_array_capacity import fixture, witness


NAME = "Spare manual override"


def author(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture(51)
    source, saved = (output / name for name in ("station-existing.studio.json", "station-arrays.studio.json"))
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, path, width == 430)
                field = page.locator("#state-list-name textarea, #state-list-name input")
                expect(field).to_be_visible()
                if width == 1440:
                    page.get_by_role("button", name="Neue Werteliste", exact=True).click()
                    expect(field).to_have_value("")
                    field.fill(NAME)
                    field.press("Tab")
                    page.locator("#state-list-save").click()
                    expect(page.locator("#state-list-report textarea")).to_have_value("Werteliste gespeichert.")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    stored_story, stored_raw = parse_studio_project(saved.read_text())
                    assert stored_story == story
                    doc = parse_document(stored_raw)
                    assert len(doc.state_lists) == 52 and len(doc.state_grids) == 50
                    added, = [item for item in doc.state_lists if item.label == NAME]
                    assert added.values == (0,)
                else:
                    scope = page.locator("#state-list-select")
                    picker = scope.get_by_role("combobox")
                    if picker.input_value() != NAME:
                        picker.click()
                        picker.fill(NAME)
                        picker.press("ArrowDown")
                        scope.get_by_role("option", name=NAME, exact=True).click()
                    expect(field).to_have_value(NAME)
                archive = output / ("adventure-desktop.zip" if width == 1440 else "adventure.zip")
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.context.close()
        browser.close()
    assert archive.read_bytes() == (output / "adventure-desktop.zip").read_bytes()
    with ZipFile(archive) as linked:
        doc = parse_document(linked.read("project.json").decode())
        assert len(doc.state_lists) == 52 and len(doc.state_grids) == 50
        assert any(item.label == NAME and item.values == (0,) for item in doc.state_lists)
        index = bytes(v ^ 0x69 for v in linked.read("tentacle.000"))
        limits, = (c for c in parse_chunks(index) if c.tag == "MAXS")
        count = int.from_bytes(index[limits.offset + 16:limits.offset + 18], "little")
        assert count >= 126  # 102 authored stores plus actual Road startup resources.
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-array-capacity.json").write_text(json.dumps({
        "passed": True, "desktop_mobile_byte_identical": True, "array_table": count,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "linked_sha256": hashes,
    }, indent=2) + "\n")


def native(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    inputs = json.loads((authored / "browser-array-capacity.json").read_text())
    assert inputs["passed"] and inputs["desktop_mobile_byte_identical"]
    archive = authored / "adventure.zip"
    assert sha256(archive.read_bytes()).hexdigest() == inputs["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("project.json", "story.json", "game-goal.json", "tentacle.000", "tentacle.001"):
            (game / name).write_bytes(linked.read(name))
    for name, value in inputs["linked_sha256"].items():
        assert sha256((game / name).read_bytes()).hexdigest() == value
    proof = play_station(game, output / "array-values", game / "project.json",
                         service_check_only=True, service_observer=witness)
    assert proof["service_check_passed"] and proof["service_observation"]["last_list_and_grid_read"]
    regression = play_station(game, output / "both-endings", game / "project.json")
    assert regression["passed"] and regression["native_both_endings_same_visible_consequence"]
    assert regression["native_checkpoint_unchanged"]
    (output / "native-array-capacity.json").write_text(json.dumps({
        **inputs, "last_list_and_grid_read": True, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "author":
        author(Path(sys.argv[2]))
    else:
        native(Path(sys.argv[2]), Path(sys.argv[3]))
