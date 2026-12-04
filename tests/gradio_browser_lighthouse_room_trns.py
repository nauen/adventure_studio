"""Write native Room TRNS metadata in the real Lighthouse studio without changing artwork."""

from contextlib import suppress
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_trns import read_classic_room_trns
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

SOURCE="ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37"
ROOM="Harbor"


def _walk(chunks):
    for chunk in chunks:
        yield chunk
        yield from _walk(chunk.children)


def read_lighthouse_harbor_index(data):
    decoded=data.translate(bytes(n^0x69 for n in range(256)))
    room,=[c for c in _walk(parse_chunks(decoded)) if c.tag=="ROOM"
           and any(int.from_bytes(decoded[h.offset+8:h.offset+10],"little")==640 for h in c.find("RMHD"))]
    chunk,=room.find("TRNS")
    return read_classic_room_trns(decoded[chunk.offset:chunk.end])


def run(source, output, author_only=False):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    story,native=parse_studio_project(source.read_text())
    original=parse_document(compose_story_project(story,native))
    expected=replace(original,rooms=tuple(
        replace(room,room_trns_index=18) if room.name==ROOM else room for room in original.rooms
    ))
    with sync_playwright() as pw:
        binary=os.environ.get("CHROMIUM_PATH")
        browser=pw.chromium.launch(headless=True,args=["--no-sandbox"],
                                   **({"executable_path":binary} if binary else {"channel":"chrome"}))

        def report():
            return page.locator("#native-project-report textarea, #native-project-report input")

        def open_project(path):
            page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen",timeout=60000)
            tab=page.get_by_role("tab",name="Native Interaktionsabläufe")
            tab.press("Enter",timeout=60000,no_wait_after=True)
            expect(tab).to_have_attribute("aria-selected","true",timeout=60000)
            expect(report()).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),timeout=90000)
            room=page.locator("#native-room input")
            if room.input_value(timeout=90000)!=ROOM:
                room.press("ArrowDown",no_wait_after=True)
                option=page.locator("#native-room").get_by_role("option",name=ROOM,exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(room).to_have_value(ROOM,timeout=60000)
            pane=page.locator("#native-room-trns")
            pane.locator("button").first.press("Enter",no_wait_after=True)
            return pane

        def receive(button, area, path):
            link=page.locator(f"{area} a[download]").first
            old=link.get_attribute("href") if link.is_visible() else None
            page.locator(button).press("Enter",no_wait_after=True)
            expect(link).to_be_visible(timeout=240000)
            if old:
                expect(link).not_to_have_attribute("href",old,timeout=240000)
            with page.expect_download(timeout=60000) as artifact:
                link.click(no_wait_after=True)
            artifact.value.save_as(str(path))

        def saved(path, wanted):
            saved_story,saved_native=parse_studio_project(path.read_text())
            assert saved_story==story and parse_document(compose_story_project(saved_story,saved_native))==wanted

        page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
        try:
            pane=open_project(source)
            index=pane.locator("#native-room-trns-index textarea, #native-room-trns-index input")
            status=pane.locator("#native-room-trns-status textarea, #native-room-trns-status input")
            expect(status).to_have_value("Compilerstandard",timeout=30000)
            index.fill("18")
            index.press("Tab")
            pane.locator("#native-room-trns-review").press("Enter",no_wait_after=True)
            expect(status).to_have_value("Harbor: Raumindex 18. Noch nicht übernommen.",timeout=60000)
            reviewed=output/"room-trns-reviewed-only.studio.json"
            receive("#studio-project-save","#studio-project-download",reviewed)
            saved(reviewed,original)
            adopt=pane.locator("#native-room-trns-adopt")
            expect(adopt).to_be_enabled(timeout=30000)
            adopt.press("Enter",no_wait_after=True)
            expect(report()).to_have_value("Harbor: Raumindex 18 gespeichert.",timeout=60000)
            edited=output/"room-trns-configured.studio.json"
            receive("#studio-project-save","#studio-project-download",edited)
            saved(edited,expected)
            page.close()
            page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
            pane=open_project(edited)
            expect(pane.locator("#native-room-trns-index textarea, #native-room-trns-index input")).to_have_value("18")
            expect(pane.locator("#native-room-trns-status textarea, #native-room-trns-status input")).to_have_value(
                "Gespeicherter Raumindex: 18",timeout=60000)
            if author_only:
                return
            game=output/"adventure.zip"
            receive("#native-game-export-button","#native-game-export-file",game)
            with ZipFile(game) as bundle:
                assert parse_document(bundle.read("project.json").decode())==expected
                assert bundle.read("story.json").decode()==story
                assert read_lighthouse_harbor_index(bundle.read("tentacle.001"))==18
                hashes={n:sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000","tentacle.001")}
            (output/"browser-room-trns.json").write_text(json.dumps({
                "passed":True,"room":ROOM,"stored_index":18,"linked_index":18,
                "linked_sha256":hashes,"saved_sha256":sha256(edited.read_bytes()).hexdigest()
            },indent=2)+"\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output/"room-trns-browser-last.png"),timeout=5000)
            raise
        finally:
            browser.close()


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]),"--author-only" in sys.argv[3:])
