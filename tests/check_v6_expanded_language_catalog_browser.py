"""Add French to the existing Lighthouse catalog through the normal editor."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from adventure_studio.localization import canonical_catalog_json, parse_catalog
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_localization import validate_story_catalog
from adventure_studio.studio_project import (
    canonical_studio_project, parse_studio_project, parse_studio_project_with_language_expansion,
)
from gradio_browser_saved_language_catalog import prepare

FIRST = "room.harbor.object.harbornote.label"
NEW_LABEL = "Carnet du port"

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
    def trace_language_queue(request):
        if request.method != "POST" or "/queue/join" not in request.url:
            return
        data = request.post_data_json or {}
        row = data.get("data") or []
        # Fixture data only; never log entire project or upload metadata.
        if len(row) in (7, 9) and isinstance(row[6], str) and "." in row[6] and " " not in row[6]:
            text = row[8] if len(row) == 9 else None
            print(f"Language queue {data.get('fn_index')} row={row[6]} text={text!r}", flush=True)
    page.on("request", trace_language_queue)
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

def pick_option(page, control, label):
    field = page.locator(f"#{control} input")
    field.click(no_wait_after=True)
    page.get_by_role("option", name=label, exact=isinstance(label, str)).click(no_wait_after=True)
    return field


def load_saved(path):
    story, raw, catalog, draft = parse_studio_project_with_language_expansion(path.read_text())
    return story, parse_document(raw), parse_catalog(catalog), draft


def chosen(page, key):
    pick_option(page, "studio-language-expansion-line", re.compile(r"^" + re.escape(key) + r" ·"))
    button = page.locator("#studio-language-expansion-save")
    expect(button).to_be_enabled()
    return page.locator("#studio-language-expansion-text textarea, #studio-language-expansion-text input")


def store_line(page, key, source, words, expected_count):
    edit = chosen(page, key)
    # The previously selected row can still have an enabled save button
    # until the queued selection returns. Wait for the loaded row, not
    # just the button, before typing into the shared textarea.
    expect(page.locator("#studio-language-expansion-original textarea")).to_have_value(source)
    expect(edit).to_have_value("")
    edit.click()
    edit.press_sequentially(words, delay=8)
    expect(edit).to_have_value(words)
    edit.press("Tab")
    expect(edit).to_have_value(words)
    print(f"Saving draft row {expected_count}: {key}", flush=True)
    pointer(page, "#studio-language-expansion-save")
    expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(
        re.compile(rf"^fr · {expected_count} übersetzt ·"))
    expect(page.locator("#studio-language-expansion-save")).to_be_disabled()


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    source, upload, document, story = prepare(output)
    _, native = parse_studio_project(source.read_text())
    base_raw = upload.read_text()
    original = parse_catalog(base_raw)
    baseline = output / "lighthouse-base.studio.json"
    baseline.write_text(canonical_studio_project(story, native, base_raw))
    # A test fixture, not a released French localization. The text the native
    # witness reads is hand authored and every other output ID is unique.
    french = {entry.id: f"Indication du phare {index:02d}" for index, entry in enumerate(original.lines, 1)}
    french[FIRST] = NEW_LABEL
    sources = {entry.id: dict(entry.translations)[original.source_language] for entry in original.lines}
    pending = output / "lighthouse-one-line.studio.json"
    completed = output / "lighthouse-with-language.studio.json"
    resized = output / "lighthouse-resaved-desktop.studio.json"
    final_430 = output / "adventure-430.zip"
    final_1440 = output / "adventure.zip"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        page = open_project(browser, baseline, 1440)
        try:
            target = page.locator("#studio-language-expansion-target input")
            expect(target).to_be_visible()
            pick_option(page, "studio-language-expansion-target", "Französisch")
            page.locator("#studio-language-expansion-start").click()
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(
                re.compile(r"^fr · 0 übersetzt ·"))
            store_line(page, FIRST, sources[FIRST], french[FIRST], 1)
            download(page, "studio-project-save", "studio-project-download", pending)
            stored_story, stored_doc, stored_base, draft = load_saved(pending)
            assert stored_story == story and stored_doc == document and stored_base == original
            assert draft.language == "fr" and len(draft.lines) == 1 and draft.lines[0].text == NEW_LABEL
            assert json.loads(pending.read_text())["format_version"] == 3
            print("Desktop saved the incomplete project with its original catalog", flush=True)
            page.close()
            page = open_project(browser, pending, 430)
            count = len(original.lines)
            expect(page.locator("#studio-language-expansion-summary textarea")).to_have_value(
                re.compile(rf"^fr · 1 übersetzt · {count-1} fehlen"))
            expect(chosen(page, FIRST)).to_have_value(NEW_LABEL)
            expect(page.locator("#studio-language-expansion-finish")).to_be_disabled()
            page.locator("#native-game-export-button").click()
            expect(page.get_by_text("Die neue Zielsprache ist noch ein Entwurf. Bitte alle fehlenden Texte ergänzen und die Sprache aktivieren.", exact=True)).to_be_visible()
            expect(page.locator("#native-game-export-file a[download]")).to_have_count(0)
            print("Mobile reopened the saved draft and refused the playable export", flush=True)
            for i, key in enumerate((key for key in french if key != FIRST), 2):
                store_line(page, key, sources[key], french[key], i)
            finish = page.locator("#studio-language-expansion-finish")
            expect(finish).to_be_enabled()
            finish.click()
            expect(page.locator("#studio-language-expansion-report textarea")).to_have_value(
                re.compile(r"^Neue Sprache aktiviert\."))
            download(page, "studio-project-save", "studio-project-download", completed)
            stored_story, stored_doc, final, draft = load_saved(completed)
            assert stored_story == story and stored_doc == document and draft is None
            assert json.loads(completed.read_text())["format_version"] == 2
            assert final.languages == ("de", "en", "fr")
            old = {entry.id: dict(entry.translations) for entry in original.lines}
            assert {entry.id: dict(entry.translations) for entry in final.lines} == {
                key: {**values, "fr": french[key]} for key, values in old.items()
            }
            validate_story_catalog(stored_doc, final)
            print(f"Activated French after {len(final.lines)} user-entered lines with old translations untouched", flush=True)
            download(page, "native-game-export-button", "native-game-export-file", final_430, timeout=240000)
            page.close()
            page = open_project(browser, completed, 1440)
            expect(page.locator("#studio-language-summary textarea")).to_be_visible()
            expect(page.locator("#studio-language-expansion-finish")).not_to_be_visible()
            download(page, "studio-project-save", "studio-project-download", resized)
            download(page, "native-game-export-button", "native-game-export-file", final_1440, timeout=240000)
            assert resized.read_bytes() == completed.read_bytes()
            assert final_430.read_bytes() == final_1440.read_bytes()
        except Exception:
            if not page.is_closed():
                page.screenshot(path=str(output / "chrome-failure.png"), timeout=10000)
                (output / "chrome-failure-aria.txt").write_text(page.locator("body").aria_snapshot())
            raise
        finally:
            browser.close()

    with ZipFile(final_1440) as bundle:
        assert parse_document(bundle.read("project.json").decode()) == document
        linked = {name: sha256(bundle.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-localization.json").write_text(json.dumps({
        "passed": True, "languages": final.languages, "pending_lines": 1, "completed_lines": len(final.lines),
        "old_catalog_sha256": sha256(base_raw.encode()).hexdigest(),
        "final_catalog_sha256": sha256(canonical_catalog_json(final).encode()).hexdigest(),
        "saved_sha256": sha256(completed.read_bytes()).hexdigest(),
        "archive_sha256": sha256(final_1440.read_bytes()).hexdigest(),
        "linked_sha256": linked,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
