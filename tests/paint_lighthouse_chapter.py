"""Prepare painted foam in the real Studio, then export the complete chapter."""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import os
import re
import sys

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_painted_palette_cycle import painted_background
from examples.lighthouse_chapter.motion import native_brush_rows
from gradio_browser_lighthouse import click_image_pixel
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

# A user-selected boundary and color sample over the original harbor painting.
POLYGON = ((0,77),(117,76),(121,81),(155,78),(178,81),(188,78),
           (187,94),(179,94),(149,101),(103,106),(105,94),(72,93),
           (55,85),(33,86),(27,94),(0,100))
SAMPLE = (103,106)


def static_harbor(source):
    """Restore only the original static paint before authoring in the browser."""
    story, raw = parse_studio_project(source.read_text())
    doc = parse_document(raw)
    room = next(r for r in doc.rooms if r.name == 'Harbor')
    bank = next(cycle for cycle in room.palette_cycles if cycle.name == 'Brandung')
    art = Path(__file__).resolve().parents[1] / 'examples/lighthouse_chapter/hafen.png'
    with Image.open(art) as plate:
        painted = native_brush_rows(plate.convert('RGB'))
    assert painted.size == (room.geometry.room_width, room.geometry.room_height)
    colors = room.palette
    pixels = bytearray(room.pixels)
    lookup = {}
    for i, index in enumerate(room.pixels):
        if bank.first <= index <= bank.last:
            rgb = painted.getpixel((i % painted.width, i // painted.width))
            if rgb not in lookup:
                lookup[rgb] = min(range(48, bank.first), key=lambda slot: sum(
                    (a-b)**2 for a,b in zip(rgb,colors[slot])))
            pixels[i] = lookup[rgb]
    palette = (*colors[:bank.first], *((0,0,0),)*(bank.last-bank.first+1), *colors[bank.last+1:])
    static = replace(room, pixels=bytes(pixels), palette=palette,
                     palette_cycles=tuple(c for c in room.palette_cycles if c != bank))
    baseline = replace(doc, rooms=tuple(static if r is room else r for r in doc.rooms))
    return canonical_studio_project(story, canonical_json(baseline))


def picture(page, selector):
    image = page.locator(selector + ' img').first
    expect(image).to_be_visible()
    response = page.request.get(image.evaluate('(img) => img.currentSrc'))
    assert response.ok
    with Image.open(BytesIO(response.body())) as raster:
        return raster.convert('RGB')


def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    static = output / 'statische-hafengrafik.studio.json'
    static.write_text(static_harbor(source))
    story,raw = parse_studio_project(static.read_text())
    base=parse_document(raw)
    old=next(r for r in base.rooms if r.name=='Harbor')
    saved=output/'das-geheimnis-des-leuchtturms.studio.json'
    mask_pixels=None
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,src in ((1440,static),(430,saved)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(src))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,'Native Interaktionsabläufe')
            field=page.locator('#native-room input')
            if field.input_value()!='Harbor':
                field.click()
                page.locator('#native-room').get_by_role('option',name='Harbor',exact=True).click(no_wait_after=True)
            expect(field).to_have_value('Harbor')
            page.locator('#native-room-color-cycles').locator('button').first.press('Enter')
            status=page.locator('#native-painted-cycle-status textarea, #native-painted-cycle-status input').first
            if width==1440:
                page.locator('#native-painted-cycle').locator('button').first.press('Enter')
                page.locator('#native-painted-cycle-load').click()
                expect(status).to_have_value('Umriss anklicken und Farbton aufnehmen.')
                art=page.locator('#native-painted-cycle-view img').first
                expect(art).to_be_visible()
                for x,y in POLYGON:
                    old_src=art.get_attribute('src')
                    click_image_pixel(page,art,x,y)
                    expect(art).not_to_have_attribute('src',old_src)
                page.locator('#native-painted-cycle-mode').get_by_role('radio',name='Farbton aufnehmen').check()
                old_src=art.get_attribute('src')
                click_image_pixel(page,art,*SAMPLE)
                expect(art).not_to_have_attribute('src',old_src)
                contrast=page.locator('#native-painted-cycle-contrast input[type=number]')
                contrast.fill('6');contrast.press('Tab')
                page.locator('#native-painted-cycle-name textarea, #native-painted-cycle-name input').first.fill('Brandung')
                period=page.locator('#native-painted-cycle-period input');period.fill('7');period.press('Tab')
                page.locator('#native-painted-cycle-review').click()
                expect(status).to_have_value(re.compile(r'\d+ ausgewählte Bildpixel, Palettenplätze \d+–\d+\. Noch nicht übernommen\.'))
                mask=picture(page,'#native-painted-cycle-mask')
                before=painted_background(old)
                mask_pixels={i for i,(a,b) in enumerate(zip(before.getdata(),mask.getdata())) if a!=b}
                assert len(mask_pixels)>100 and mask.size==before.size
                page.locator('#native-painted-cycle').screenshot(path=str(output/'autoren-brandung.png'))
                page.locator('#native-painted-cycle-adopt').click()
                expect(status).to_have_value(re.compile('Farbzyklus übernommen'))
                download(page,'studio-project-save','studio-project-download',saved)
            else:
                chooser=page.locator('#native-cycle-selected input')
                chooser.click(no_wait_after=True)
                page.locator('#native-cycle-selected').get_by_role('option',name='Brandung',exact=True).click(no_wait_after=True)
                expect(chooser).to_have_value('Brandung')
                page.locator('#native-cycle-preview').click()
                expect(page.locator('#native-cycle-status textarea, #native-cycle-status input').first).to_have_value(re.compile('Harbor: Hintergrund nach'))
                a,b=(picture(page,'#native-cycle-'+field) for field in ('before','after'))
                actual={i for i,(x,y) in enumerate(zip(a.getdata(),b.getdata())) if x!=y}
                assert actual and actual <= mask_pixels, 'Farbwechsel außerhalb der gemalten Auswahl'
                page.locator('#native-room-color-cycles').screenshot(path=str(output/'autoren-brandung-mobil.png'))
            download(page,'native-game-export-button','native-game-export-file',output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            page.context.close()
        browser.close()
    restored_story, restored_raw=parse_studio_project(saved.read_text())
    after=parse_document(restored_raw)
    new=next(r for r in after.rooms if r.name=='Harbor')
    assert restored_story==story
    assert after==replace(base,rooms=tuple(replace(old,pixels=new.pixels,palette=new.palette,palette_cycles=new.palette_cycles) if r.name=='Harbor' else r for r in base.rooms))
    assert {i for i,(a,b) in enumerate(zip(old.pixels,new.pixels)) if a!=b}==mask_pixels
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()


if __name__=='__main__':
    author(*map(Path,sys.argv[1:]))
