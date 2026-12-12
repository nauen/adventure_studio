"""Phase-3 browser handoff: edit the mounted timeline and save its exact export."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from check_station_timeline_contract import TARGET, check_browser_exports
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select


# Index in the existing authored scene, control in the same normal action form.
CUT = ((3, "native-action-x", "504", "496", "496"),
       (4, "native-action-amount", "3", "2", "Dauer: 2 s"),
       (7, "native-action-x", "480", "472", "472"),
       (11, "native-action-amount", "6", "4", "Dauer: 4 s"))


def run(output):
    from playwright.sync_api import expect, sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (output / name for name in
                                    ("start.studio.json", "schnitt.studio.json", "1440.zip", "430.zip"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for url in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{url}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                select(page, "native-room", TARGET[0])
                select(page, "native-hotspot", TARGET[1])
                sequence = " / ".join(TARGET)
                selector = page.locator("#native-condition-sequence")
                selector.get_by_role("combobox").click()
                selector.get_by_role("option", name=re.compile(re.escape(sequence))).click()
                timeline = page.locator("#studio-cutscene-preview")
                expect(timeline).to_be_visible()
                expect(timeline.get_by_role("heading", name="Ton und Musik")).to_be_visible()
                expect(timeline.get_by_role("heading", name="Figuren")).to_be_visible()
                expect(timeline.get_by_role("heading", name="Kamera")).to_be_visible()

                def card(index):
                    return timeline.locator(f'[data-step-index="{index}"]')

                def pick(index):
                    picker = page.get_by_role("combobox", name="Schritt auswählen", exact=True)
                    picker.click()
                    page.get_by_role("option", name=re.compile(rf"^{index + 1}\. ")).click()

                for index, field, old, updated, witness in CUT:
                    pick(index)
                    control = page.locator(f"#{field} input")
                    expect(control).to_have_value(old if width == 1440 else updated)
                    if width == 1440:
                        control.fill(updated)
                        page.locator("#native-action-replace").click()
                    expect(card(index)).to_contain_text(witness)
                expect(card(6)).to_contain_text("Wartet auf die Figur")
                expect(card(8)).to_contain_text("Wartet auf die Kamera")
                if width == 1440:
                    pick(4)
                    loaded = page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                    amount = page.locator("#native-action-amount input")
                    expect(loaded).to_have_value(re.compile(r"Schritt 5$"))
                    page.locator("#studio-cutscene-later").click()
                    expect(card(5)).to_contain_text("Dauer: 2 s")
                    expect(loaded).to_have_value(re.compile(r"Schritt 6$"))
                    expect(amount).to_have_value("2")
                    page.locator("#studio-cutscene-undo").click()
                    expect(card(4)).to_contain_text("Dauer: 2 s")
                    expect(loaded).to_have_value(re.compile(r"Schritt 5$"))
                    expect(amount).to_have_value("2")
                    expect(page.locator("#studio-cutscene-undo")).to_be_disabled()
                    # No dropdown input after undo: the normal replace form must
                    # already point at the restored selection and loaded step.
                    for check in ("1", "2"):
                        amount.fill(check)
                        page.locator("#native-action-replace").click()
                        expect(card(4)).to_contain_text(f"Dauer: {check} s")
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    bounds = timeline.bounding_box()
                    assert bounds and 0 <= bounds["x"] <= bounds["x"] + bounds["width"] <= width + 1
                download(page, "native-game-export-button", "native-game-export-file", archive)
            except Exception:
                page.screenshot(path=str(output / f"st06-{width}-failure.png"), timeout=10000)
                (output / f"st06-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    evidence = check_browser_exports(seed, saved, desktop, mobile)
    (output / "browser-timeline.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
