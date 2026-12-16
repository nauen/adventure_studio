"""Lighthouse: edit a seventeen-language catalog in the normal visual editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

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


EDITED = {"cs": "Ceska poznamka", "tr": "Deniz feneri defteri"}


def pick_option(page, control, label):
    field = page.locator(f"#{control} input")
    field.click(no_wait_after=True)
    page.get_by_role("option", name=label, exact=isinstance(label, str)).click(no_wait_after=True)
    return field


def author(page, original, report):
    note = next(line for line in parse_catalog(original).lines if line.id == NOTE_LABEL)
    names = dict(note.translations)
    pick_option(page, "studio-language-line",
                re.compile(r"^Harbor · .*: Name · " + re.escape(names["en"]) + r" \(übersetzt\)$"))
    group = page.locator("#studio-language-page input")
    expect(group).to_have_value("Tschechisch bis Schwedisch", timeout=60000)
    first = page.locator("#studio-language-translation-1 textarea, #studio-language-translation-1 input")
    expect(first).to_have_value(names["cs"], timeout=30000)
    first.fill(EDITED["cs"])
    pick_option(page, "studio-language-page", "tr")
    expect(first).to_have_value(names["tr"], timeout=30000)
    first.fill(EDITED["tr"])
    pick_option(page, "studio-language-page", "Tschechisch bis Schwedisch")
    expect(first).to_have_value(EDITED["cs"], timeout=30000)
    pick_option(page, "studio-language-page", "tr")
    expect(first).to_have_value(EDITED["tr"], timeout=30000)
    pointer(page, "#studio-language-save")
    expect(report).to_have_value("Übersetzungen übernommen.", timeout=30000)


def verify_catalog(blob, original):
    previous, actual = parse_catalog(original), parse_catalog(blob)
    assert actual.languages == previous.languages == LANGUAGES
    expected = tuple(LocalizedLine(line.id, tuple(
        (code, EDITED.get(code, value)) for code, value in line.translations
    )) if line.id == NOTE_LABEL else line for line in previous.lines)
    assert actual.lines == expected


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, upload, document, story = prepare(output)
    original = upload.read_text()
    expected_saved = output / "lighthouse-with-language.studio.json"
    linked = output / "adventure.zip"
    seed = output / "unedited.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = open_project(browser, source)
        try:
            page.locator("#native-localization-catalog input[type=file]").set_input_files(str(upload))
            expect(page.locator('#native-localization-catalog [aria-label="translations-to-attach.json"]')).to_be_visible(timeout=60000)
            download(page, "studio-project-save", "studio-project-download", seed)
            assert parse_studio_project_with_catalog(seed.read_text())[2] == original
            page.close()
            for width in (1440, 430):
                page = open_project(browser, seed, width)
                report = page.locator("#studio-language-report textarea, #studio-language-report input")
                author(page, original, report)
                saved = expected_saved if width == 1440 else output / "lighthouse-phone.studio.json"
                download(page, "studio-project-save", "studio-project-download", saved)
                got_story, got_native, catalog = parse_studio_project_with_catalog(saved.read_text())
                assert got_story == story and parse_document(got_native) == document
                verify_catalog(catalog, original)
                page.close()
                page = open_project(browser, saved, width)
                note = next(line for line in parse_catalog(catalog).lines if line.id == NOTE_LABEL)
                pick_option(page, "studio-language-line",
                            re.compile(r"^Harbor · .*: Name · " + re.escape(dict(note.translations)["en"]) + r" \(übersetzt\)$"))
                first = page.locator("#studio-language-translation-1 textarea, #studio-language-translation-1 input")
                expect(first).to_have_value(EDITED["cs"], timeout=30000)
                pick_option(page, "studio-language-page", "tr")
                expect(first).to_have_value(EDITED["tr"], timeout=30000)
                archive = linked if width == 1440 else output / "adventure-phone.zip"
                download(page, "native-game-export-button", "native-game-export-file", archive, timeout=240000)
                if width == 430:
                    assert saved.read_bytes() == expected_saved.read_bytes()
                    assert archive.read_bytes() == linked.read_bytes()
                page.close()
            with ZipFile(linked) as archive:
                assert parse_document(archive.read("project.json").decode()) == document
                hashes = {name: sha256(archive.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
            (output / "browser-localization.json").write_text(json.dumps({
                "passed": True, "languages": LANGUAGES,
                "saved_sha256": sha256(expected_saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(linked.read_bytes()).hexdigest(), "linked_sha256": hashes,
                "edited": EDITED, "viewports": [1440, 430],
            }, indent=2) + "\n")
        except Exception:
            if not page.is_closed():
                page.screenshot(path=output / "browser-failure.png")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
