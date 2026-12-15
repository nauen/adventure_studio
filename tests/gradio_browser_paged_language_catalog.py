"""Lighthouse: attach a ten-language catalog using the normal visual editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright

from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json, parse_catalog
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.story_localization import validate_story_catalog
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project, parse_studio_project_with_catalog
from adventure_studio.studio_sequences import edit_voice_variant, import_room_sound
from gradio_browser_saved_language_catalog import prepare as prepare_reference


LANGUAGES = ("cs", "da", "de", "en", "es", "fi", "fr", "hu", "it", "nl", "no", "pl", "pt", "ro", "sk", "sv", "tr")
NOTE_LABEL = "room.harbor.object.harbornote.label"
VOICE = {"en": 440, "de": 660, "fi": 550, "tr": 770}


def prepare(output: Path):
    source, upload, _, story = prepare_reference(output)
    _, native = parse_studio_project(source.read_text())
    with TemporaryDirectory() as work:
        for language, asset, subtitle in (("fi", "VoiceFinnish", "Majakan merkki"), ("tr", "VoiceTurkish", "Deniz feneri sinyali")):
            sound = Path(work) / f"{asset}.voc"
            sound.write_bytes(original_voc_effect(VOICE[language], 3500))
            native = import_room_sound(native, "Harbor", asset, str(sound))
            native = edit_voice_variant(native, "Harbor|HarborNote|Close", 0, language, asset, subtitle)
    source.write_text(canonical_studio_project(story, native))
    document = parse_document(native)
    original = parse_catalog(upload.read_text())
    labels = {"fi": "Majakan muistiinpano", "tr": "Deniz feneri notu"}
    catalog = LanguageCatalog("en", LANGUAGES, tuple(
        LocalizedLine(line.id, tuple(
            (language, dict(line.translations).get(language,
                labels.get(language, f"{language.upper()} note") if line.id == NOTE_LABEL else dict(line.translations)["en"]))
            for language in LANGUAGES))
        for line in original.lines))
    validate_story_catalog(document, catalog)
    upload.write_text(canonical_catalog_json(catalog))
    return source, upload, document, story


def pointer(page, selector, name=None):
    target = page.locator(selector)
    if name:
        target = target.filter(has_text=re.compile(f"^{re.escape(name)}$"))
    coordinates = target.evaluate("""node => {
        node.scrollIntoView({block: "center", inline: "center"});
        const box = node.getBoundingClientRect();
        const x = box.x + box.width / 2, y = box.y + box.height / 2;
        if (!box.width || !box.height || node.disabled || !node.contains(document.elementFromPoint(x, y)))
            throw new Error("The requested Studio control is not visible and unobstructed");
        return {x, y};
    }""")
    page.mouse.click(coordinates["x"], coordinates["y"])


def download(page, button, wrapper, path, *, timeout=120000):
    pointer(page, f"#{button}")
    selector = f"#{wrapper} a[download]"
    link = page.locator(selector)
    failed = page.locator(f"#{wrapper}").get_by_text("Error", exact=True)
    expect(link.or_(failed).first).to_be_visible(timeout=timeout)
    if failed.is_visible():
        raise AssertionError(f"Studio reported an error while building {wrapper}: {page.locator(f'#{wrapper}').inner_text()}")
    with page.expect_download(timeout=60000) as artifact:
        pointer(page, selector)
    artifact.value.save_as(str(path))


def open_project(browser, path, width=1440):
    page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
    for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
        page.route(f"https://{host}/**", lambda route: route.abort())
    page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
    page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
    expect(page.locator("#story-change-report textarea, #story-change-report input")).to_have_value(
        "Gemeinsames Studio-Projekt geladen", timeout=60000)
    if width == 430:
        page.get_by_role("button", name="More tabs", exact=True).click()
        page.get_by_role("button", name="Native Interaktionsabläufe", exact=True).click()
    else:
        pointer(page, "[role=tab]", "Native Interaktionsabläufe")
    expect(page.get_by_role("tab", name="Native Interaktionsabläufe", exact=True)).to_have_attribute("aria-selected", "true")
    return page



def edit_or_verify_last_page(page, document, story, *, edit):
    from gradio_browser_v6_costume_preload import select
    from adventure_studio.studio_language_catalog import current_source_texts

    expect(page.locator("#studio-language-summary textarea")).to_have_value(re.compile(r"\d+ übersetzt · 0 fehlen"))
    picker = page.locator("#studio-language-line [role=combobox]")
    source = current_source_texts(document, story)[NOTE_LABEL]
    preview = source[:86] + ("…" if len(source) > 86 else "")
    note = next(h for room in document.rooms if room.name == "Harbor" for h in room.hotspots if h.id == "HarborNote")
    wanted = f"Harbor · {note.label or note.id}: Name · {preview}"
    option = page.get_by_role("option", name=re.compile("^" + re.escape(wanted) + r" \(.*\)$"))
    # Project load refreshes the form; a queued refresh may close an open list.
    # Reopen the ordinary chooser if that happens, never submit a raw catalog key.
    for _ in range(3):
        if not option.is_visible():
            picker.press("Escape")
            picker.click()
        try:
            option.click(timeout=3500)
            break
        except PlaywrightTimeout:
            continue
    else:
        raise AssertionError(f"Could not select the visible translation row {wanted!r}")
    expect(page.locator("#studio-language-original textarea")).to_have_value(source)
    german = page.locator("#studio-language-translation-3 textarea")
    expect(german).to_be_visible()
    if edit:
        german.fill("Neue Notiz am Kai")
    else:
        expect(german).to_have_value("Neue Notiz am Kai")
    select(page, "studio-language-page", "tr")
    last = page.locator("#studio-language-translation-1 textarea")
    expect(last).to_have_value("Deniz feneri notu" if edit else "Yeni fener notu")
    if edit:
        last.fill("Yeni fener notu")
        page.locator("#studio-language-save").click()
        expect(page.locator("#studio-language-report textarea")).to_have_value("Übersetzungen übernommen.")
    expect(last).to_have_value("Yeni fener notu")

def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, upload, document, story = prepare(output)
    expected = upload.read_text()
    _, raw = parse_studio_project(source.read_text())
    source.write_text(canonical_studio_project(story, raw, expected))
    upload.unlink()
    saved = output / "lighthouse-with-language.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = open_project(browser, source)
        try:
            expect(page.locator('#native-localization-catalog [aria-label="language-catalog.json"]')).to_be_visible(timeout=60000)
            edit_or_verify_last_page(page, document, story, edit=True)
            download(page, "studio-project-save", "studio-project-download", saved)
            restored_story, restored_native, catalog = parse_studio_project_with_catalog(saved.read_text())
            assert restored_story == story and parse_document(restored_native) == document
            assert parse_catalog(catalog).languages == LANGUAGES
            compare = {line.id: dict(line.translations) for line in parse_catalog(expected).lines}
            compare[NOTE_LABEL].update(de="Neue Notiz am Kai", tr="Yeni fener notu")
            assert {line.id: dict(line.translations) for line in parse_catalog(catalog).lines} == compare
            page.close()
            page = open_project(browser, saved)

            expect(page.locator('#native-localization-catalog [aria-label="language-catalog.json"]')).to_be_visible(timeout=60000)
            edit_or_verify_last_page(page, document, story, edit=False)
            resaved = output / "lighthouse-resaved.studio.json"
            download(page, "studio-project-save", "studio-project-download", resaved)
            assert resaved.read_bytes() == saved.read_bytes()
            linked = output / "adventure.zip"
            download(page, "native-game-export-button", "native-game-export-file", linked, timeout=240000)
            page.close()
            page = open_project(browser, saved, 430)
            edit_or_verify_last_page(page, document, story, edit=False)
            phone = output / "lighthouse-phone.studio.json"
            download(page, "studio-project-save", "studio-project-download", phone)
            assert phone.read_bytes() == saved.read_bytes()
            phone_zip = output / "adventure-phone.zip"
            download(page, "native-game-export-button", "native-game-export-file", phone_zip, timeout=240000)
            assert phone_zip.read_bytes() == linked.read_bytes()
            with ZipFile(linked) as archive:
                assert parse_document(archive.read("project.json").decode()) == document
                hashes = {name: sha256(archive.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-localization.json").write_text(json.dumps({
                "passed": True, "languages": LANGUAGES,
                "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
                "catalog_sha256": sha256(catalog.encode()).hexdigest(),
                "archive_sha256": sha256(linked.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if not page.is_closed():
                page.screenshot(path=output / "browser-failure.png")
                (output / "browser-failure-aria.txt").write_text(page.locator("body").aria_snapshot())
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
