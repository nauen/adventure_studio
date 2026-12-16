"""Remove two authored route polygons with one confirmation and one undo."""
from pathlib import Path
import re
import sys

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_room_walkbox
from check_v6_walkbox_query_history import ROOM, digest, native as native_query, source, verify


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    story, raw = source()
    raw = author_room_walkbox(raw, ROOM, 4, "101,18; 134,18; 134,46; 101,46")
    source_file, final = (output / name for name in ("source.studio.json", "removed.studio.json"))
    source_file.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    with sync_playwright() as pw:
        engine = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry in ((1440, source_file), (430, final)):
            page = engine.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, entry, mobile=width == 430)
                options = page.locator("#native-walkbox-group")
                preview = page.locator("#native-walkbox-group-remove-preview")
                apply = page.locator("#native-walkbox-group-apply")
                status = page.locator("#native-project-report textarea, #native-project-report input")
                undo = page.locator("#native-walkbox-history-undo")
                redo = page.locator("#native-walkbox-history-redo")

                def save(destination):
                    download(page, "studio-project-save", "studio-project-download", destination)
                    active_story, active = parse_studio_project(destination.read_text())
                    assert active_story == story
                    return active

                if width == 1440:
                    for number in (2, 4):
                        options.get_by_role("combobox").click()
                        options.get_by_role("option", name=f"Laufbereich {number}", exact=True).click()
                    preview.click()
                    expect(apply).to_have_text("Ausgewählte Laufbereiche entfernen")
                    expect(page.locator("#native-walkbox-group-summary")).to_contain_text("Laufbereiche 2, 4")
                    expect(page.locator("#native-walkbox-group-image img").first).to_be_visible()
                    assert save(output / "preview-only.studio.json") == raw
                    apply.click()
                    expect(status).to_have_value(f"{ROOM}: 2 Laufbereiche entfernt.")
                    verify(save(output / "first-removal.studio.json"), 2)
                    undo.click()
                    expect(status).to_have_value(re.compile("Laufzonen-Änderung rückgängig gemacht"))
                    assert save(output / "restored.studio.json") == raw
                    redo.click()
                    expect(status).to_have_value(re.compile("Laufzonen-Änderung wiederholt"))
                    verify(save(final), 2)
                    assert digest(final) == digest(output / "first-removal.studio.json")
                else:
                    expect(undo).to_be_disabled()
                    verify(save(output / "mobile.studio.json"), 2)
                    assert digest(final) == digest(output / "mobile.studio.json")
                    expect(preview).to_be_visible()
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        engine.close()


def native(output):
    native_query(output)
    (output / "walkbox-query-history.json").rename(output / "walkbox-group-removal.json")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
