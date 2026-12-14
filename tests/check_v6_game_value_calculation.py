"""Author puzzle calculations in both normal editors and read the actual game results."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_value_calculation import CALCULATE_GAME_VALUE_KIND, CalculateGameValueStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, ROOM_CUE_WAIT, append_sequence_step, save_room_cue, save_state_list
from check_v6_named_native_inspection import native
from check_v6_room_state_native_inspection import PANEL, ROOM
from examples.build_station import EXAMPLE, author_project

CUE = "Prüfwerte berechnen"
OPS = (("Summe", "Addieren", "+", -4), ("Differenz", "Subtrahieren", "-", -10),
       ("Produkt", "Multiplizieren", "*", -21), ("Quotient", "Ganzzahlig teilen", "/", -2))


def seed(output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, key = save_state_list(raw, None, "Messreihe", [3, 5])
    for name, value in (("Divisor", 3), ("Nullteiler", 0), ("Listenwahl", 0),
                        ("BeiNull", 17), ("BeiFehlplatz", 27), *((name, 0) for name, *_ in OPS)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, f"var:{name}", value)
    raw, cue = save_room_cue(raw, ROOM, None, CUE)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ROOM_CUE_START, None, None, cue, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", ROOM_CUE_WAIT, None, None, cue, 2)
    output.write_text(canonical_studio_project(story, raw))
    return key


def verify(saved, key):
    _, raw = parse_studio_project(saved.read_text())
    doc = parse_document(raw)
    cue = next(cue for cue in doc.room_cues if cue.label == CUE)
    seq = next(seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Close"))
    assert cue.steps == tuple(CalculateGameValueStep(name, -7, op, "var:Divisor")
                              for name, _, op, _ in OPS), cue.steps
    assert seq.steps[-2:] == (
        CalculateGameValueStep("BeiNull", -7, "/", "var:Nullteiler"),
        CalculateGameValueStep("BeiFehlplatz", -7, "/", f"var:cellvar:{key}:Listenwahl"),
    ), seq.steps


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    seed_file, saved, normal, mobile, diagnostic = (output / name for name in
        ("seed.studio.json", "calculation.studio.json", "normal.zip", "normal-mobile.zip", "diagnostic.zip"))
    key = seed(seed_file)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, normal), (430, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def field(element):
                return page.locator(f"#{element}").get_by_role("combobox")

            def literal(element):
                value = field(element)
                value.fill("-7")
                value.press("Enter")
                expect(value).to_have_value("-7")

            try:
                open_project(page, seed_file if width == 1440 else saved, width == 430)
                select(page, "native-hotspot", PANEL)
                select(page, "room-cue-select", CUE)
                if width == 1440:
                    select(page, "room-cue-action", CALCULATE_GAME_VALUE_KIND)
                    for i, (name, label, _, _) in enumerate(OPS, 1):
                        select(page, "room-cue-target", name)
                        literal("room-cue-source")
                        select(page, "room-cue-calculation-right", "Divisor")
                        select(page, "room-cue-comparison", label)
                        page.locator("#room-cue-add").click()
                        expect(page.locator("#room-cue-status textarea")).to_have_value(
                            f"Aktionen gespeichert: {i} {'Schritt' if i == 1 else 'Schritte'}.")
                    select(page, "native-action-verb", "Close")
                    select(page, "native-action-kind", CALCULATE_GAME_VALUE_KIND)
                    for target, rhs in (("BeiNull", "Variable: Nullteiler"),
                                        ("BeiFehlplatz", "Werteliste: Messreihe · Platz aus Listenwahl")):
                        select(page, "native-action-target", f"Variable: {target}")
                        literal("native-action-actor")
                        select(page, "native-action-animation", rhs)
                        select(page, "native-choice-fallback", "Ganzzahlig teilen")
                        page.locator("#native-action-add").click()
                        expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(target))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    verify(saved, key)
                else:
                    for i, (name, label, _, _) in enumerate(OPS, 1):
                        field("room-cue-step").click()
                        page.locator("#room-cue-step").get_by_role("option", name=re.compile(rf"^{i}\. ")).click()
                        expect(field("room-cue-target")).to_have_value(name)
                        expect(field("room-cue-source")).to_have_value("-7")
                        expect(field("room-cue-calculation-right")).to_have_value("Divisor")
                        expect(field("room-cue-comparison")).to_have_value(label)
                download(page, "native-game-export-button", "native-game-export-file", path)
                if width == 430:
                    assert normal.read_bytes() == mobile.read_bytes()
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    select(page, "native-inspection-value", "Summe")
                    extras = page.locator("#native-inspection-extra")
                    for name in (*(x[0] for x in OPS[1:]), "BeiNull", "BeiFehlplatz"):
                        extras.get_by_role("combobox").click()
                        extras.get_by_role("option", name=name, exact=True).click()
                    download(page, "native-inspection-build", "native-inspection-file", diagnostic)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    expected = (*((name, (0, result)) for name, _, _, result in OPS[1:]),
                ("BeiNull", (17, 17)), ("BeiFehlplatz", (27, 27)))
    native(normal, diagnostic, output, value="Summe", readings=(0, -4), extra_readings=expected,
           frame_area=(380, 240, 680, 382))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
