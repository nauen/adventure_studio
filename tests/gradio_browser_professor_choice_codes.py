"""Author the two archive choices in normal Studio and compare saved mobile bytes."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import SelectGameValueStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_professor import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, select
from replay_station_v6_costume_preload import LINKED
from test_v6_choice_game_value import LABEL


VALUES = [41, 7, 83]
ACT_PATHS = (("Photo", None), ("Notebook", -9))
HINTS = (
    (41, "FACH EINS", 49), (7, "FACH ZWEI", 73), (83, "FACH DREI", 97),
    (-9, "ERSATZCODE", 121), (12, "CODE UNVERAENDERT", 145),
)


def source_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for hotspot, verb, position in (("Photo", "Push", 1), ("Photo", "Open", 2),
                                    ("Notebook", "Open", 3), ("Photo", "Close", 4), ("Notebook", "Close", 0)):
        raw = append_sequence_step(raw, "Office", hotspot, verb, "Spielvariable setzen",
                                   None, None, "var:Archivfach", position)
    raw = append_sequence_step(raw, "Office", "Photo", "Push", "Spielvariable setzen",
                               None, None, "var:Code", 12)
    for code, text, y in HINTS:
        raw = append_sequence_step(raw, "Office", "Notebook", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 120, y, subtitle=text)
        raw = set_sequence_condition(raw, "Office|Notebook|LookAt", "var:Code", code)
    return canonical_studio_project(story, raw)


def run(output, from_desktop=None):
    output.mkdir(parents=True, exist_ok=True)
    mobile = from_desktop is not None
    original = output / "professor-original.studio.json"
    if not mobile:
        original.write_text(source_project())
    saved, game = output / "professor-choice.studio.json", output / "adventure.zip"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        page = None
        diagnostics = []

        def control(item):
            return page.locator(f"#{item} input, #{item} textarea").first

        def load(path):
            nonlocal page
            if page is not None:
                page.context.close()
            page = browser.new_page(viewport={"width": 390 if mobile else 1440, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            traffic = []
            page.on("pageerror", lambda error: traffic.append({"page_error": str(error)}))
            page.on("console", lambda event: (
                traffic.append({"console_error": event.text}) if event.type == "error" else None))

            def protocol(request):
                if request.method != "POST" or "127.0.0.1:7860" not in request.url:
                    return
                path = request.url.split("7860")[-1]
                if not any(route in path for route in ("/queue/join", "/run/", "/api/")):
                    return
                try:
                    body = json.loads(request.post_data or "{}")
                except (ValueError, TypeError):
                    return
                if isinstance(body, dict) and "fn_index" in body:
                    data = [str(x)[:96] for x in body.get("data", ())]
                    traffic.append({"path": request.url.split("7860")[-1], "fn_index": body["fn_index"],
                                    "data": data})

            page.on("request", protocol)
            page.on("response", lambda response: traffic.append({"http_status": response.status,
                "path": response.url.split("7860")[-1]}) if response.status >= 400 else None)
            diagnostics.append(traffic)
            page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded")
            config = page.request.get("http://127.0.0.1:7860/config").json()
            wrappers = {component["id"]: component.get("props", {}).get("elem_id")
                        for component in config["components"]}
            (output / "interaction-event-map.json").write_text(json.dumps({
                dep["id"]: {"targets": [[wrappers.get(id_), event] for id_, event in dep["targets"]],
                            "inputs": [wrappers.get(id_) for id_ in dep["inputs"]],
                            "outputs": [wrappers.get(id_) for id_ in dep["outputs"]]}
                for dep in config["dependencies"]
                if any((wrappers.get(id_) or "").startswith("native-")
                       for id_, _event in dep["targets"])
            }, indent=2) + "\n")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(control("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen", timeout=60000)
            name = "Native Interaktionsabläufe"
            tab = page.get_by_role("tab", name=name, exact=True)
            more = page.get_by_role("button", name="More tabs", exact=True)
            expect(tab.or_(more).first).to_be_visible(timeout=60000)
            if tab.is_visible():
                tab.click()
            else:
                more.click()
                page.get_by_role("button", name=name, exact=True).click()
            expect(tab).to_have_attribute("aria-selected", "true")
            expect(control("native-project-report")).to_have_value(re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"))
            select(page, "native-room", "Office")
            # Verify that the room-dependent author controls are ready, not
            # just that the global upload finished.
            select(page, "native-hotspot", "Photo")
            expect(control("native-workspace-context")).to_have_value(re.compile("Office"))

        def open_sequence(hotspot, verb):
            select(page, "native-condition-sequence", f"Office / {hotspot} / {verb} [sonst/immer]")
            expect(control("native-condition-selection")).to_have_value(f"Office / {hotspot} / {verb}", timeout=30000)
            expect(control("native-action-step-selection")).to_have_value(f"Office / {hotspot} / {verb} / Schritt 1")

        def choice_form(fallback):
            expect(control("native-action-kind")).to_have_value(LABEL)
            expect(control("native-action-actor")).to_have_value("Variable: Archivfach")
            expect(control("native-action-target")).to_have_value("Variable: Code")
            expect(control("native-action-subtitle")).to_have_value("\n".join(map(str, VALUES)))
            expect(control("native-action-amount")).to_have_value("" if fallback is None else str(fallback))

        def author(hotspot, fallback):
            # Paired existing interaction provides a deterministic, distinct
            # loaded identity and visible editor state before authoring Pull.
            open_sequence(hotspot, "Close")
            expect(control("native-action-kind")).to_have_value("Spielvariable setzen")
            select(page, "native-hotspot", hotspot)
            select(page, "native-action-verb", "Pull")
            expect(control("native-action-verb")).to_have_value("Pull")
            select(page, "native-action-kind", LABEL)
            expect(control("native-action-actor")).to_have_accessible_name("Auswahlwert (Platznummer)")
            select(page, "native-action-actor", "Variable: Archivfach")
            select(page, "native-action-target", "Variable: Code")
            values = control("native-action-subtitle")
            values.fill("\n".join(map(str, VALUES)))
            values.press("Tab")
            amount = control("native-action-amount")
            expect(amount).to_have_accessible_name("Ersatzwert (optional)")
            expect(amount).to_have_value("")
            if fallback is not None:
                amount.fill(str(fallback))
                amount.press("Tab")
            choice_form(fallback)
            page.locator("#native-action-add").click()
            expect(control("native-condition-selection")).to_have_value(f"Office / {hotspot} / Pull", timeout=30000)
            expect(control("native-action-steps")).to_have_value(re.compile(r"1\. Wert anhand einer Auswahl setzen: Archivfach → Code"))

        try:
            if mobile:
                load(from_desktop / saved.name)
            else:
                load(original)
                for hotspot, fallback in ACT_PATHS:
                    author(hotspot, fallback)
                download(page, "studio-project-save", "studio-project-download", saved)
                load(saved)
            for hotspot, fallback in ACT_PATHS:
                open_sequence(hotspot, "Close")
                open_sequence(hotspot, "Pull")
                expect(control("native-action-steps")).to_have_value(re.compile(r"Archivfach → Code"))
                choice_form(fallback)
            if mobile:
                download(page, "studio-project-save", "studio-project-download", saved)
            download(page, "native-game-export-button", "native-game-export-file", game)
            if mobile:
                assert saved.read_bytes() == (from_desktop / saved.name).read_bytes()
                assert game.read_bytes() == (from_desktop / game.name).read_bytes()
            with ZipFile(game) as linked:
                doc = parse_document(linked.read("project.json").decode())
                for hotspot, fallback in ACT_PATHS:
                    seq, = (seq for seq in doc.interaction_sequences if
                            (seq.room, seq.hotspot_id, seq.verb) == ("Office", hotspot, "Pull"))
                    assert seq.steps == (SelectGameValueStep("Code", "Archivfach", tuple(VALUES), fallback),)
                hashes = {name: sha256(linked.read(name)).hexdigest() for name in LINKED}
            (output / "browser-professor-choice.json").write_text(json.dumps({
                "project_sha256": sha256(saved.read_bytes()).hexdigest(),
                "archive_sha256": sha256(game.read_bytes()).hexdigest(), "linked_sha256": hashes,
            }, indent=2) + "\n")
        except Exception:
            if page is not None:
                page.screenshot(path=str(output / "professor-choice-browser-failure.png"), timeout=10000)
            raise
        finally:
            (output / "interaction-browser-events.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
            browser.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
