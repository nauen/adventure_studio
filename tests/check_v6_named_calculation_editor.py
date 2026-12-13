"""Normal Studio inputs, save/reopen, and the same linked native game on both screens."""
from hashlib import sha256
from pathlib import Path
import os
import sys
from zipfile import ZipFile

from adventure_studio.scumm_named_calculation import CalculateWithNamedFormula
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import NAMED_CALCULATION_KIND
from check_v6_linked_named_calculation import PANEL, ROOM, seed

LABEL = "Wartungswert"
CASES = (("Open", "20", "CalibrationA"), ("Close", "8", "CalibrationB"))


def verify(raw):
    document = parse_document(raw)
    formula, = document.named_calculations
    assert (formula.label, formula.inputs, formula.expression) == (LABEL, ("Messwert",), ("+", ("*", "Messwert", 2), 1))
    for verb, number, target in CASES:
        sequence, = (item for item in document.interaction_sequences
                     if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb))
        assert sequence.steps == (CalculateWithNamedFormula(formula.id, target, (int(number),)),)


def browser(output, *, export=True):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    baseline, saved, desktop, mobile = (output / name for name in (
        "seed.studio.json", "saved.studio.json", "desktop-reopened.studio.json", "mobile.studio.json"))
    baseline.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        expect.set_options(timeout=60000)
        for width, entry, result in ((1440, baseline, saved), (1440, saved, desktop), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            choose = lambda widget, text: select(page, widget, text)
            try:
                open_project(page, entry, width == 430)
                label = page.locator("#named-calculation-label textarea")
                name = page.locator("#named-calculation-input textarea")
                report = page.locator("#named-calculation-report textarea")
                number_input = page.locator("#named-calculation-number input")
                adjustment = page.locator("#named-calculation-offset input")
                if entry == baseline:
                    label.fill(LABEL)
                    name.fill("Messwert")
                    choose("named-calculation-operator", "Multiplizieren")
                    number_input.fill("2")
                    adjustment.fill("1")
                    page.locator("#named-calculation-save").click()
                    expect(report).to_have_value("Berechnung gespeichert.")
                    choose("native-hotspot", PANEL)
                    for verb, value, target in CASES:
                        choose("native-action-verb", verb)
                        kind = page.locator("#native-action-kind [role=combobox]")
                        if kind.input_value() != NAMED_CALCULATION_KIND:
                            kind.fill(NAMED_CALCULATION_KIND)
                            kind.press("ArrowDown")
                            page.locator("#native-action-kind").get_by_role(
                                "option", name=NAMED_CALCULATION_KIND, exact=True).click()
                        choose("native-action-formula", LABEL)
                        choose("native-action-target", f"Variable: {target}")
                        argument = page.locator("#native-action-formula-input-1 [role=combobox]")
                        expect(argument).to_have_accessible_name("Messwert: Spielwert oder Zahl")
                        argument.fill(value)
                        argument.press("Enter")
                        page.locator("#native-action-add").click()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(
                            f"1. {NAMED_CALCULATION_KIND} → {target}")
                else:
                    choose("named-calculation-select", LABEL)
                    expect(label).to_have_value(LABEL)
                    expect(name).to_have_value("Messwert")
                    expect(number_input).to_have_value("2")
                    expect(adjustment).to_have_value("1")
                for verb, value, target in CASES:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(NAMED_CALCULATION_KIND)
                    expect(page.locator("#native-action-formula [role=combobox]")).to_have_value(LABEL)
                    expect(page.locator("#native-action-formula-input-1 [role=combobox]")).to_have_value(value)
                    expect(page.locator("#native-action-target [role=combobox]")).to_have_value(f"Variable: {target}")

                download(page, "studio-project-save", "studio-project-download", result)
                _, raw = parse_studio_project(result.read_text())
                verify(raw)
                if export and entry != baseline:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    assert saved.read_bytes() == desktop.read_bytes() == mobile.read_bytes()
    if export:
        a, b = output / "1440.zip", output / "430.zip"
        assert a.read_bytes() == b.read_bytes()
        with ZipFile(a) as archive:
            verify(archive.read("project.json").decode())
        print("Desktop/430 export matches:", sha256(a.read_bytes()).hexdigest())


def native(output):
    from check_v6_linked_named_calculation import check_linked
    from check_v6_named_native_inspection import extract

    archive = output / "430.zip"
    assert archive.read_bytes() == (output / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    verify((game / "project.json").read_text())
    check_linked(game, game / "project.json", output)


if __name__ == "__main__":
    mode, folder, *options = sys.argv[1:]
    if mode == "native":
        native(Path(folder))
    else:
        browser(Path(folder), export="--no-export" not in options)
