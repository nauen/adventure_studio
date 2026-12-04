"""Future acceptance: author the exact Lighthouse note and verify its linked indices."""

from contextlib import suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_object_background_key import compose_object_indices
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from indexed_object_slot_fixture import ACCEPTED_PROJECT, OBJECT, ROOM, create
from opaque_object_smap_probe import read_named_object_smap


def run(source, fixture_files, output, png=False):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==ACCEPTED_PROJECT
    story,native=parse_studio_project(source.read_text())
    fixture=create(native)
    desired_art=fixture.note_b if png else fixture.note_a
    target=fixture_files/("note_b.png" if png else "note_a.bmp")
    original=parse_document(compose_story_project(story,native))

    def current(raw, key):
        d=parse_document(compose_story_project(story,raw))
        room=next(r for r in d.rooms if r.name==ROOM)
        h=next(h for h in room.hotspots if h.id==OBJECT)
        assert h.sprite_pixels==desired_art.indices and h.object_background_key==key
        baseline=next(r for r in original.rooms if r.name==ROOM)
        assert room.palette==fixture.background.palette and room.pixels==baseline.pixels
        assert tuple(o for o in room.hotspots if o.id!=OBJECT)==tuple(
            o for o in baseline.hotspots if o.id!=OBJECT
        )
        assert tuple(r for r in d.rooms if r.name!=ROOM)==tuple(r for r in original.rooms if r.name!=ROOM)
        return room,h

    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])

        def select(element,text):
            wrap=page.locator("#"+element)
            expect(wrap).to_be_visible(timeout=90000)
            wrap.scroll_into_view_if_needed(timeout=90000)
            field=wrap.locator("input")
            if field.input_value(timeout=90000)!=text:
                field.press("ArrowDown",no_wait_after=True)
                option=wrap.get_by_role("option",name=text,exact=True)
                expect(option).to_be_visible(timeout=30000)
                option.click(no_wait_after=True)
            expect(field).to_have_value(text,timeout=60000)

        def activate(path):
            page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(page.locator("#story-change-report textarea")).to_have_value(
                "Gemeinsames Studio-Projekt geladen",timeout=60000)
            tab=page.get_by_role("tab",name="Native Interaktionsabläufe")
            tab.press("Enter",no_wait_after=True,timeout=60000)
            expect(tab).to_have_attribute("aria-selected","true",timeout=60000)
            expect(report()).to_have_value(
                re.compile("Story, Actors, Costumes und Interaktionen gemeinsam geladen"),timeout=90000)
            select("native-room",ROOM)

        def report():
            return page.locator("#native-project-report textarea, #native-project-report input")

        def panel(element):
            pane=page.locator("#"+element)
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

        page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
        try:
            activate(source)
            pane=panel("native-indexed-background")
            pane.locator("#native-indexed-background-file input[type=file]").set_input_files(
                str(fixture_files/"background.bmp"))
            expect(pane.get_by_text("background.bmp",exact=True)).to_be_visible(timeout=60000)
            bg_apply=pane.locator("#native-indexed-background-apply")
            bg_preview=pane.locator("#native-indexed-background-preview")
            bg_report=pane.locator("#native-indexed-background-status textarea, #native-indexed-background-status input")
            for attempt in range(2):
                bg_preview.press("Enter",no_wait_after=True)
                expect(bg_report).to_have_value(
                    re.compile(r"Geänderte RGB-Plätze: 24. Noch nicht übernommen."),timeout=60000)
                expect(bg_apply).to_be_enabled(timeout=30000)
                bg_apply.click(no_wait_after=True)
                result=page.wait_for_function("""() => {
                    const value = document.querySelector('#native-project-report textarea, #native-project-report input')?.value;
                    if (value === 'Indizierter Raumhintergrund für Harbor gespeichert.') return 'saved';
                    if (document.body.innerText.includes('das aktuelle Bild für diesen Raum zuerst erneut prüfen')) return 'stale';
                    return false;
                }""",timeout=60000).json_value()
                if result=="saved":
                    break
                assert attempt==0, "Room image review went stale twice before apply."
            select("native-hotspot",OBJECT)
            pane=panel("native-indexed-object-image")
            file=pane.locator("#native-indexed-object-image-file input[type=file]")
            review=pane.locator("#native-indexed-object-image-review")
            summary=pane.locator("#native-indexed-object-image-status textarea, #native-indexed-object-image-status input")
            apply=pane.locator("#native-indexed-object-image-apply")
            file.set_input_files(str(fixture_files/("bad_note.png" if png else "bad_note.bmp")))
            review.press("Enter",no_wait_after=True)
            expect(summary).to_have_value(re.compile(r"Kein gültiges Objektbild: .*24"),timeout=60000)
            expect(apply).to_be_disabled()
            pane.locator('#native-indexed-object-image-file button[aria-label="Clear"]').press(
                "Enter",no_wait_after=True)
            expect(file).to_be_attached(timeout=30000)
            file.set_input_files(str(target))
            expect(pane.get_by_text(target.name,exact=True)).to_be_visible(timeout=60000)
            review.press("Enter",no_wait_after=True)
            expect(summary).to_have_value(re.compile(r"Belegte Palettenplätze: 2, 7, 24. Noch nicht übernommen."),timeout=60000)
            expect(apply).to_be_enabled(timeout=30000)
            apply.click(no_wait_after=True)
            expect(report()).to_have_value("Indiziertes Objektbild für Harbor/HarborNote IM01 gespeichert.",timeout=60000)
            saved=output/"exact-indexed-object.studio.json"
            receive("#studio-project-save","#studio-project-download",saved)
            saved_story,saved_native=parse_studio_project(saved.read_text())
            assert saved_story==story
            current(saved_native,None)
            # Fresh frontend, then exercise the previous object-key feature.
            page.close()
            page=browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
            activate(saved)
            select("native-hotspot",OBJECT)
            key=panel("native-object-background-key")
            select("object-key-index","Platz 2")
            key.locator("#object-key-check").press("Enter",no_wait_after=True)
            notice=key.locator("#object-key-status textarea, #object-key-status input")
            expect(notice).to_have_value(re.compile(r"98 ersetzte Pixel.*Noch nicht gespeichert"),timeout=60000)
            key.locator("#object-key-save").press("Enter",no_wait_after=True)
            expect(notice).to_have_value(re.compile(r"(?:Gespeicherter Platz 2|Platz 2 gespeichert).*98"),timeout=60000)
            keyed=output/"keyed-exact-indexed-object.studio.json"
            receive("#studio-project-save","#studio-project-download",keyed)
            keyed_story,raw=parse_studio_project(keyed.read_text())
            assert keyed_story==story
            room,note=current(raw,2)
            linked=output/"adventure.zip"
            receive("#native-game-export-button","#native-game-export-file",linked)
            expected=compose_object_indices(room,note,1,2)
            with ZipFile(linked) as bundle:
                current(bundle.read("project.json").decode(),2)
                hashes={n:sha256(bundle.read(n)).hexdigest() for n in ("tentacle.000","tentacle.001")}
                oid,size,actual=read_named_object_smap(bundle.read("tentacle.001"),b"Notiz",1)
                assert size==(16,16) and expected==actual
                assert sum(a!=b for a,b in zip(actual,note.sprite_pixels))==98 and actual.count(24)==98
            (output/"browser-exact-object-image.json").write_text(json.dumps({
                "passed":True,"used_source":target.name,"object_id":oid,
                "linked_sha256":hashes,"saved_sha256":sha256(keyed.read_bytes()).hexdigest(),
                "native_indices_sha256":sha256(actual).hexdigest(),
                "replaced_indices":98,"retained_alias_indices":98,"unchanged_border":60
            },indent=2)+"\n")
        except Exception:
            with suppress(BrowserError):
                page.screenshot(path=str(output/"indexed-object-browser-failure.png"),timeout=5000)
            raise
        finally:
            browser.close()


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),"--png" in sys.argv[4:])
