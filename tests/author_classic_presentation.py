"""Normal Studio authoring of one shared presentation on the accepted Sternzeichen."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json
import sys
import re
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document, RoomCue
from adventure_studio.scumm_verb_presentation import ClassicPresentation
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_service import change_puzzle
from check_current_studio_release import download, digest
from studio_browser_tabs import select_studio_tab


def author(source, out):
    out.mkdir(parents=True, exist_ok=True)
    source_digest = digest(source)
    assert source_digest == "361610fe475f186c62218a537974ad78b785b2bc7ecd655bd9247bdaab32f08e"
    story, native = parse_studio_project(source.read_text())
    old = parse_document(native)
    original_colors = next(c.steps for c in old.room_cues if c.label == "Nachtpalette der Bedienleiste")
    duplicates = tuple(c for c in old.room_cues if c == RoomCue(c.room,c.id,c.label,original_colors,start_on_entry=True))
    assert len(duplicates) == 4 and len(original_colors) == 5
    expected_profile = ClassicPresentation("mit", "Zurueck", "Zurueck zum vorigen Raum.", original_colors)
    names = {"OpenDome": ("Kuppeltuer","Die Tuer zur Sternkuppel."),
             "ArchiveRoute": ("Kartenarchiv","Hier geht es zum Kartenarchiv."),
             "DeckRoute": ("Wettersteg","Hier geht es zum Wettersteg.")}
    expected_story = story
    for identity,(label,description) in names.items():
        puzzle = next(p for p in parse_story_document(expected_story).puzzles if p.id==identity)
        expected_story = change_puzzle(expected_story,identity,puzzle.title,puzzle.requires,label,description).story_json
    saved = out / source.name
    desktop = out / "das-letzte-sternzeichen.zip"
    mobile = out / "mobile.zip"

    def control(page, name):
        return page.locator("#studio-presentation-" + name + " :is(input,textarea)").first

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=120000)
        try:
            def open_project(path, width):
                page = browser.new_page(viewport={"width":width,"height":930}, accept_downloads=True)
                page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report :is(input,textarea)").first).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(page,"Projektübersicht")
                page.get_by_text("Spielweite Präsentation: Farben und Aktionswörter",exact=True).click()
                page.locator("#studio-presentation-load").click()
                expect(control(page,"status")).to_have_value("Gespeicherte Projektvorgaben geladen.")
                return page
            page = open_project(source,1440)
            page.locator("#studio-presentation-german").click()
            expect(control(page,"with")).to_have_value("mit")
            page.locator("#studio-presentation-copy").click()
            expect(control(page,"status")).to_have_value(re.compile("4 identische reine Farbabläufe"))
            expect(control(page,"colors-enabled")).to_be_checked()
            control(page,"replace-duplicates").check()
            page.locator("#studio-presentation-save").click()
            expect(control(page,"status")).to_have_value(re.compile("4 identische lokale Farbabläufe ersetzt"))
            page.screenshot(path=str(out/"studio-gemeinsame-praesentation.png"))
            select_studio_tab(page,"Rätsel")
            for identity,(label,description) in names.items():
                puzzle = next(p for p in parse_story_document(story).puzzles if p.id==identity)
                wrapper = page.locator("#story-puzzle-select")
                field = wrapper.get_by_role("combobox")
                if field.input_value() != puzzle.title:
                    field.click()
                    wrapper.get_by_role("option",name=puzzle.title,exact=True).click()
                expect(field).to_have_value(puzzle.title)
                name = page.locator("#story-puzzle-target-name textarea, #story-puzzle-target-name input").first
                desc = page.locator("#story-puzzle-target-description textarea, #story-puzzle-target-description input").first
                expect(name).to_be_visible()
                expect(name).to_have_value("")
                name.fill(label)
                desc.fill(description)
                page.get_by_role("button",name="Rätseländerung prüfen",exact=True).click()
                report = page.locator("#story-change-report :is(input,textarea)").first
                expect(report).to_have_value(re.compile("VORSCHAU"))
                page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
                expect(report).to_have_value(re.compile("ÜBERNOMMEN"))
            download(page,"studio-project-save","studio-project-download",saved)
            actual_story, actual_native = parse_studio_project(saved.read_text())
            actual = parse_document(actual_native)
            assert expected_story == actual_story and actual.classic_presentation == expected_profile
            assert actual.room_cues == tuple(c for c in old.room_cues if c not in duplicates)
            for before, after in zip(old.rooms,actual.rooms):
                assert before.name == after.name
                # Only generated return words are authored anew. All art,
                # puzzle resources, clickable bounds, and other words survive.
                forward = {"DoorRoute"+identity:text for identity,text in names.items()}
                expected = tuple(replace(h,label="Zurueck",description="Zurueck zum vorigen Raum.")
                    if h.label=="back" and h.exit_destination else
                    replace(h,label=forward[h.id][0],description=forward[h.id][1])
                    if h.id in forward else h for h in before.hotspots)
                assert after == replace(before,hotspots=expected)
            assert replace(actual,rooms=old.rooms,room_cues=old.room_cues,classic_presentation=None) == old
            select_studio_tab(page,"Native Interaktionsabläufe")
            download(page,"native-game-export-button","native-game-export-file",desktop)
            page.context.close()
            page = open_project(saved,430)
            expect(control(page,"with")).to_have_value("mit")
            expect(control(page,"back")).to_have_value("Zurueck")
            expect(control(page,"colors-enabled")).to_be_checked()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
            page.screenshot(path=str(out/"studio-mobile-praesentation.png"))
            select_studio_tab(page,"Native Interaktionsabläufe")
            download(page,"studio-project-save","studio-project-download",out/"mobile.studio.json")
            download(page,"native-game-export-button","native-game-export-file",mobile)
            assert (out/"mobile.studio.json").read_bytes() == saved.read_bytes()
            assert desktop.read_bytes() == mobile.read_bytes()
            with ZipFile(desktop) as z:
                assert parse_document(z.read("project.json").decode()) == actual
                assert z.testzip() is None
            assert digest(source)==source_digest
            report = {"passed":True,"removed_redundant_room_cues":[c.room for c in duplicates],
                      "source":source_digest,"project":digest(saved),"game":digest(desktop),
                      "desktop_mobile_zip_equal":True,"ordinary_reopen_equal":True,
                      "all_other_resources_preserved":True,"named_forward_passages":names}
            (out/"presentation-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report,indent=2),flush=True)
        except BaseException:
            if "page" in locals():
                page.screenshot(path=str(out/"presentation-browser-failure.png"),timeout=20000)
            raise
        finally:
            browser.close()


if __name__=="__main__":
    author(Path(sys.argv[1]),Path(sys.argv[2]))
