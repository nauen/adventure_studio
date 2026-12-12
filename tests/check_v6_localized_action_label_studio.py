"""Author translated action labels through the ordinary Studio form."""
from hashlib import sha256
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright,expect
from examples.build_station import EXAMPLE,author_project
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project,parse_studio_project_with_catalog
from adventure_studio.story_localization import story_text_inventory,validate_story_catalog
from adventure_studio.localization import LanguageCatalog,LocalizedLine,canonical_catalog_json,parse_catalog
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import save_custom_verb
from gradio_browser_v6_costume_preload import download,select


def run(out, reopen=None):
    out.mkdir(parents=True, exist_ok=True)
    seed, saved = (out / name for name in ('locale-seed.studio.json', 'locale-saved.studio.json'))
    if reopen is not None:
        data = reopen.read_bytes()
        assert sha256(data).hexdigest() == "26c6acbb43bc5e21a1a251e25a41bb3e9ec1376ac68c176cca47199cead7b0b4"
        saved.write_bytes(data)
    else:
        with TemporaryDirectory() as work:
            story,raw=parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        # Unlocalized control action is part of the test project, not the new authoring result.
        raw, _ = save_custom_verb(raw, None, 'Check', 150, 192, ord('v'))
        base=story_text_inventory(parse_document(raw))
        catalog=LanguageCatalog('en',('de','en'),tuple(LocalizedLine(k,(('de',v),('en',v))) for k,v in base.items()))
        seed.write_text(canonical_studio_project(story,raw,canonical_catalog_json(catalog)))
    with sync_playwright() as pw:
        executable = os.environ.get('STUDIO_TEST_CHROMIUM')
        launch = {'executable_path': executable} if executable else {'channel': 'chrome'}
        app = pw.chromium.launch(**launch, args=['--no-sandbox'])
        expect.set_options(timeout=30000)
        for width,input_file in ((1440, saved if reopen else seed), (430, saved)):
            page=app.new_page(viewport={'width':width,'height':900},accept_downloads=True)
            for host in ('fonts.googleapis.com','fonts.gstatic.com'):
                page.route(f'https://{host}/**',lambda route:route.abort())
            try:
                page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
                page.locator('#studio-project-file input[type=file]').set_input_files(str(input_file))
                expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
                tab = page.get_by_role('tab', name='Projektübersicht', exact=True)
                if tab.is_visible():
                    tab.click()
                else:
                    page.get_by_role('button', name='More tabs', exact=True).click()
                    page.get_by_role('button', name='Projektübersicht', exact=True).click()
                checkbox=page.get_by_role('checkbox',name='Beschriftung je Spielsprache')
                if width == 1440 and reopen is None:
                    page.locator('#studio-custom-verb-label textarea').fill('Scan')
                    page.locator('#studio-custom-verb-x input').fill('75')
                    page.locator('#studio-custom-verb-key textarea, #studio-custom-verb-key input').fill('z')
                    checkbox.check()
                    tabla=page.locator('#studio-custom-verb-translations')
                    expect(tabla.get_by_role('gridcell',name='de',exact=True)).to_be_visible()
                    cells=tabla.get_by_role('gridcell')
                    cells.last.dblclick()
                    field = tabla.locator("textarea:visible, input[type=text]:visible").last
                    expect(field).to_be_focused()
                    field.fill('Scannen')
                    field.press('Enter')
                    expect(cells.last).to_contain_text('Scannen')
                    page.locator('#studio-custom-verb-save').click()
                    expect(page.locator('#studio-custom-verb-status textarea')).to_have_value('Spielaktion gespeichert: Scan.')
                    download(page,'studio-project-save','studio-project-download',saved)
                    _,reopened,locales=parse_studio_project_with_catalog(saved.read_text())
                    doc=parse_document(reopened)
                    validate_story_catalog(doc,parse_catalog(locales))
                    verb = next(item for item in doc.custom_verbs if item.label == 'Scan')
                    assert (verb.catalog_key, verb.x, verb.key) == ('action.ascustomverb1.label', 75, ord('z'))
                    assert dict(next(line.translations for line in parse_catalog(locales).lines
                                     if line.id == verb.catalog_key)) == {'de': 'Scannen', 'en': 'Scan'}
                else:
                    select(page,'studio-custom-verb-select','Scan')
                    expect(checkbox).to_be_checked()
                    expect(page.locator('#studio-custom-verb-translations').get_by_role('gridcell').last).to_contain_text('Scannen')
                tab = page.get_by_role('tab', name='Native Interaktionsabläufe', exact=True)
                if tab.is_visible():
                    tab.click()
                else:
                    page.get_by_role('button', name='More tabs', exact=True).click()
                    page.get_by_role('button', name='Native Interaktionsabläufe', exact=True).click()
                expect(tab).to_have_attribute('aria-selected', 'true')
                download(page, 'native-game-export-button', 'native-game-export-file',
                         out / f'locale-{width}.zip')
            except Exception:
                (out/f'locale-{width}-aria.txt').write_text(page.locator('body').aria_snapshot())
                page.screenshot(path=str(out/f'locale-{width}.png'))
                raise
            finally:
                page.context.close()

    desktop, mobile = ((out / f'locale-{width}.zip').read_bytes() for width in (1440, 430))
    assert desktop == mobile, 'Desktop and mobile game archives must be identical'
    with ZipFile(out / 'locale-1440.zip') as archive:
        linked = {name: sha256(archive.read(name)).hexdigest() for name in ('tentacle.000', 'tentacle.001')}
    (out / 'browser-localized-action.json').write_text(json.dumps({
        'desktop': 1440, 'mobile': 430, 'archive_sha256': sha256(desktop).hexdigest(),
        'saved_sha256': sha256(saved.read_bytes()).hexdigest(), 'linked_sha256': linked,
    }, indent=2) + '\n')


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
