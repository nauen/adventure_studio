"""Edit a real Lighthouse catalog through the normal Studio, not a JSON editor."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.localization import parse_catalog
from adventure_studio.studio_language_catalog import catalog_editor_rows, current_source_texts
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project_with_catalog
from gradio_browser_saved_language_catalog import prepare

NAME_KEY = "room.harbor.object.harbornote.label"
TEXT_KEY = "room.harbor.object.harbornote.description"
NEW = {NAME_KEY: "Notiz am Kai", TEXT_KEY: "Das Leuchtfeuer ist noch aus."}


def translations(raw):
    return {entry.id: dict(entry.translations) for entry in parse_catalog(raw).lines}


def browser(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download

    output.mkdir(parents=True, exist_ok=True)
    seed, upload, document, original_story = prepare(output)
    _, native, _ = parse_studio_project_with_catalog(seed.read_text())
    original = upload.read_text()
    original_rows = translations(original)
    inventory = current_source_texts(document, original_story)
    rows = {row.key: row for row in catalog_editor_rows(parse_catalog(original), inventory)}
    note = next(h for room in document.rooms if room.name == "Harbor" for h in room.hotspots if h.id == "HarborNote")
    expected = {key: dict(values) for key, values in original_rows.items()}
    for key, text in NEW.items():
        expected[key]["de"] = text
    attached = output / "attached.studio.json"
    attached.write_text(canonical_studio_project(original_story, native, original))
    upload.unlink()
    saved, desktop, mobile = (
        output / name for name in ("lighthouse-with-language.studio.json", "desktop.studio.json", "mobile.studio.json"))
    with sync_playwright() as pw:
        app = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, attached, saved), (1440, saved, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                page.goto(os.environ.get("LANG_EDITOR_TEST_URL", "http://127.0.0.1:7860/"), wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(entry))
                expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                native_tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
                if width == 430:
                    page.get_by_role("button", name="More tabs", exact=True).click()
                    page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
                else:
                    native_tab.click()
                expect(native_tab).to_have_attribute("aria-selected", "true")
                expect(page.locator("#studio-language-summary textarea")).to_have_value(
                    re.compile(r"\d+ übersetzt · 0 fehlen"))
                for key, changed in NEW.items():
                    source = inventory[key]
                    preview = source[:86] + ("…" if len(source) > 86 else "")
                    kind = "Name" if key == NAME_KEY else "Beschreibung"
                    state = "prüfen" if entry == attached and rows[key].status == "review" else "übersetzt"
                    match = f"Harbor · {note.label or note.id}: {kind} · {preview} ({state})"
                    field = page.locator("#studio-language-line [role=combobox]")
                    if field.input_value() != match:
                        field.click()
                        page.locator("#studio-language-line").get_by_role("option", name=match, exact=True).click()
                    expect(field).to_have_value(match)
                    expect(page.locator("#studio-language-original textarea")).to_have_value(source)
                    current = page.locator("#studio-language-translation-1 textarea")
                    expect(current).to_have_value(original_rows[key]["de"] if entry == attached else changed)
                    if entry == attached:
                        current.fill(changed)
                        page.locator("#studio-language-save").click()
                        expect(page.locator("#studio-language-report textarea")).to_have_value("Übersetzungen übernommen.")
                download(page, "studio-project-save", "studio-project-download", result)
                _, _, catalog = parse_studio_project_with_catalog(result.read_text())
                assert translations(catalog) == expected
                if export and entry != attached:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()
    assert saved.read_bytes() == desktop.read_bytes() == mobile.read_bytes()
    if export:
        linked = output / "adventure.zip"
        (output / "430.zip").rename(linked)
        assert linked.read_bytes() == (output / "1440.zip").read_bytes()
        with ZipFile(linked) as archive:
            hashes = {name: sha256(archive.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
        (output / "browser-localization.json").write_text(json.dumps({
            "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "linked_sha256": hashes, "changed_text_ids": list(NEW),
            "archive_sha256": sha256(linked.read_bytes()).hexdigest()}, indent=2) + "\n")


def native(output):
    from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
    from replay_saved_language_catalog import run as play_language

    play_language(output, require_visible_selector=True)
    game = output / "game"
    with ZipFile(output / "adventure.zip") as bundle:
        for name in ("game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    # The target language changes were compiled into the exact played export.
    linked = bytes(value ^ 0x69 for value in (game / "tentacle.001").read_bytes())
    for phrase in NEW.values():
        assert phrase.encode("ascii") in linked, phrase
    end = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                          bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    exit_codes = [end.get("uninterrupted_native_ending_exit_code"), end.get("loaded_native_ending_exit_code")]
    assert end["passed"] and exit_codes == [0, 0]
    (output / "native-language-editor.json").write_text(json.dumps({
        "passed": True, "actual_edited_texts": list(NEW.values()), "ending_exit_codes": exit_codes,
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    if "--native" in sys.argv[2:]:
        native(Path(sys.argv[1]))
    else:
        browser(Path(sys.argv[1]), export="--no-export" not in sys.argv[2:])
