"""Attach translations to Lighthouse, then reopen and export without the input file."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.story_localization import story_text_inventory, validate_story_catalog
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project, parse_studio_project_with_catalog
from adventure_studio.studio_sequences import append_sequence_step, edit_voice_variant, import_room_sound, set_sequence_skippable
from examples.build_lighthouse import EXAMPLE, author_project


def prepare(output):
    with TemporaryDirectory() as work:
        work = Path(work)
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), work))
        for name, pitch in (("VoiceBase", 440), ("VoiceAlt", 660)):
            voice = work / f"{name}.voc"
            voice.write_bytes(original_voc_effect(pitch, 3500))
            native = import_room_sound(native, "Harbor", name, str(voice))
        identity = ("Harbor", "HarborNote", "Close")
        native = append_sequence_step(native, *identity, "Gesprochene Zeile",
                                      None, None, "VoiceBase", None, subtitle="I can repair the signal.")
        native = edit_voice_variant(native, "|".join(identity), 0, "de", "VoiceAlt", "Ich kann das Signal reparieren.")
        native = set_sequence_skippable(native, "|".join(identity), True)
    source = output / "lighthouse.studio.json"
    source.write_text(canonical_studio_project(story, native))
    document = parse_document(native)
    inventory = story_text_inventory(document)
    key = "room.harbor.object.harbornote.label"
    assert key in inventory
    catalog = LanguageCatalog("en", ("de", "en"), tuple(
        LocalizedLine(i, (("de", "Hafennotiz" if i == key else value), ("en", value)))
        for i, value in inventory.items()
    ))
    validate_story_catalog(document, catalog)
    upload = output / "translations-to-attach.json"
    upload.write_text(canonical_catalog_json(catalog))
    return source, upload, document, story


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, upload, document, original_story = prepare(output)
    catalog = upload.read_text()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=120000)
        def new_page():
            opened = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            opened.set_default_timeout(120000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                opened.route(f"https://{host}/**", lambda route: route.abort())
            return opened

        page = new_page()

        def open_project(path):
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            tab = page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)
            tab.click(no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected", "true")

        def download(button, box, path, *, previous_href=None):
            page.locator("#" + button).click(no_wait_after=True)
            link = page.locator(f"#{box} a[download]").first
            expect(link).to_be_visible(timeout=240000)
            if previous_href is not None:
                expect(link).not_to_have_attribute("href", previous_href)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(path))

        def export_game(path):
            page.get_by_text("Spielbares SCUMM-ZIP erzeugen (experimentell)", exact=True).click(no_wait_after=True)
            page.locator("#studio-scummc-path textarea, #studio-scummc-path input").fill(os.environ["ADVENTURE_STUDIO_SCUMMC"])
            download("native-game-export-button", "native-game-export-file", path)

        control = page.locator("#native-localization-catalog")
        open_project(source)
        control.locator("input[type=file]").set_input_files(str(upload))
        expect(control.locator(f'[aria-label="{upload.name}"]')).to_be_visible()
        saved = output / "lighthouse-with-language.studio.json"
        download("studio-project-save", "studio-project-download", saved)
        restored_story, restored_native, restored_catalog = parse_studio_project_with_catalog(saved.read_text())
        assert restored_story == original_story and parse_document(restored_native) == document
        assert restored_catalog == catalog

        before = output / "before-reopen.zip"
        export_game(before)
        upload.unlink()
        page.close()
        page = new_page()
        open_project(saved)
        control = page.locator("#native-localization-catalog")
        attached = control.locator('[aria-label="language-catalog.json"]')
        try:
            expect(attached).to_be_visible(timeout=15000)
        except AssertionError:
            (output / "reopen-control.html").write_text(control.evaluate("(node) => node.outerHTML"))
            control.screenshot(path=str(output / "reopen-control.png"), timeout=5000)
            raise
        reopened = output / "lighthouse-resaved.studio.json"
        download("studio-project-save", "studio-project-download", reopened)
        assert reopened.read_bytes() == saved.read_bytes()
        linked = output / "adventure.zip"
        export_game(linked)
        assert linked.read_bytes() == before.read_bytes()
        with ZipFile(linked) as z:
            assert parse_document(z.read("project.json").decode()) == document
            hashes = {name: sha256(z.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}

        # Opening a different old project in the same tab must not inherit the translations.
        project_file = page.locator("#studio-project-file")
        project_file.get_by_role("button", name="Clear", exact=True).click(no_wait_after=True)
        project_file.locator("input[type=file]").set_input_files(str(source))
        expect(attached).to_have_count(0)
        expect(control.locator("input[type=file]")).to_have_count(1)
        href = page.locator("#studio-project-download a[download]").first.get_attribute("href")
        other = output / "lighthouse-old-resaved.studio.json"
        download("studio-project-save", "studio-project-download", other, previous_href=href)
        assert other.read_bytes() == source.read_bytes()
        (output / "browser-localization.json").write_text(json.dumps({
            "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
            "catalog_sha256": sha256(catalog.encode()).hexdigest(), "linked_sha256": hashes,
        }, indent=2) + "\n")

        browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
