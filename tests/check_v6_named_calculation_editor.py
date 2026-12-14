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

from test_v6_multi_input_calculation import CALLS, FALLBACK, FORMULA, INPUTS, LABEL

PREVIEW = "((„Gesamtwert“ ÷ „Anzahl“) + 1)"


def verify(raw):
    document = parse_document(raw)
    formula, = document.named_calculations
    assert (formula.label, formula.inputs, formula.expression, formula.zero_divisor_result) == (
        LABEL, INPUTS, FORMULA, FALLBACK)
    for verb, operands_target, operands in CALLS:
        sequence, = (item for item in document.interaction_sequences
                     if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb))
        assert sequence.steps == (CalculateWithNamedFormula(formula.id, operands_target, operands),)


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
                names = page.locator("#named-calculation-inputs textarea")
                report = page.locator("#named-calculation-report textarea")
                preview = page.locator("#named-calculation-preview textarea")
                fallback = page.locator("#named-calculation-fallback input")
                use_fallback = page.locator("#named-calculation-use-fallback").get_by_role("checkbox")
                if entry == baseline:
                    label.fill(LABEL)
                    names.fill("\n".join(INPUTS))

                    def use(kind, widget, option, expected):
                        page.locator("#named-calculation-kind").get_by_text(kind, exact=True).click()
                        choose(widget, option)
                        page.locator("#named-calculation-apply").click()
                        expect(preview).to_have_value(expected)

                    use("Rechenart", "named-calculation-operator", "Addieren", "(0 + 1)")
                    choose("named-calculation-part", "Ergebnis › Links: 0")
                    use("Rechenart", "named-calculation-operator", "Ganzzahlig teilen", "((0 ÷ 1) + 1)")
                    choose("named-calculation-part", "Ergebnis › Links › Links: 0")
                    use("Eingabe", "named-calculation-parameter", INPUTS[0], "((„Gesamtwert“ ÷ 1) + 1)")
                    choose("named-calculation-part", "Ergebnis › Links › Rechts: 1")
                    use("Eingabe", "named-calculation-parameter", INPUTS[1], PREVIEW)
                    page.locator("#named-calculation-save").click()
                    expect(page.get_by_text("Bitte ein Ergebnis für den Fall angeben, dass der Teiler null ist.",
                                            exact=False).first).to_be_visible()
                    use_fallback.check()
                    fallback.fill(str(FALLBACK))
                    page.locator("#named-calculation-save").click()
                    expect(report).to_have_value("Berechnung gespeichert.")
                    choose("native-hotspot", PANEL)
                    for verb, target, operands in CALLS:
                        choose("native-action-verb", verb)
                        kind = page.locator("#native-action-kind [role=combobox]")
                        if kind.input_value() != NAMED_CALCULATION_KIND:
                            kind.fill(NAMED_CALCULATION_KIND)
                            kind.press("ArrowDown")
                            page.locator("#native-action-kind").get_by_role(
                                "option", name=NAMED_CALCULATION_KIND, exact=True).click()
                        choose("native-action-formula", LABEL)
                        choose("native-action-target", f"Variable: {target}")
                        for index, (name, value) in enumerate(zip(INPUTS, operands), 1):
                            argument = page.locator(f"#native-action-formula-input-{index} [role=combobox]")
                            expect(argument).to_have_accessible_name(f"{name}: Spielwert oder Zahl")
                            argument.fill(str(value))
                            argument.press("Enter")
                        page.locator("#native-action-add").click()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(
                            f"1. {NAMED_CALCULATION_KIND} → {target}")
                else:
                    choose("named-calculation-select", LABEL)
                    expect(label).to_have_value(LABEL)
                    expect(names).to_have_value("\n".join(INPUTS))
                    expect(preview).to_have_value(PREVIEW)
                    expect(use_fallback).to_be_checked()
                    expect(fallback).to_have_value(str(FALLBACK))
                    choose("named-calculation-part", "Ergebnis › Links › Links: „Gesamtwert“")
                    expect(page.locator("#named-calculation-parameter [role=combobox]")).to_have_value(INPUTS[0])
                for verb, target, operands in CALLS:
                    choose("native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(NAMED_CALCULATION_KIND)
                    expect(page.locator("#native-action-formula [role=combobox]")).to_have_value(LABEL)
                    for index, value in enumerate(operands, 1):
                        expect(page.locator(f"#native-action-formula-input-{index} [role=combobox]")).to_have_value(str(value))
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
