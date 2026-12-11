"""Move the proven costume witness out of a mask using the normal visual editor."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import move_actor
from adventure_studio.studio_project import parse_studio_project
from check_v6_costume_layout_browser import ACTOR, ROOM, X, Y, verify
from gradio_browser_v6_costume_preload import download, open_project, select

UNMASKED_X = 220


def run(evidence, out):
    out.mkdir(parents=True, exist_ok=True)
    source, saved = (out / n for n in ("masked-position.studio.json", "layout.studio.json"))
    with ZipFile(evidence) as archive:
        source.write_bytes(archive.read("layout.studio.json"))
        assert sha256(archive.read("game-430.zip")).hexdigest() == "2db75b9690869568218596256900cc90b30773356b3f7b737e282f013a08f0a7"
    story, raw = parse_studio_project(source.read_text())
    target = parse_document(move_actor(raw, ACTOR, ROOM, UNMASKED_X, Y, "W"))
    room = next(r for r in target.rooms if r.name == ROOM)
    for plane in room.zplanes:
        for y in range(Y-8, Y+8):
            row = y*room.geometry.room_width
            assert not any(plane.pixels[row+UNMASKED_X-18:row+UNMASKED_X+10])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                select(page, "native-placement-actor", ACTOR)
                xp = page.locator("#native-placement-x input")
                expect(xp).to_have_value(str(X if width == 1440 else UNMASKED_X))
                expect(page.locator("#native-placement-y input")).to_have_value(str(Y))
                expect(page.locator("#native-placement-direction input")).to_have_value("W")
                expect(page.locator("#native-placement-room input")).to_have_value(ROOM)
                if width == 1440:
                    xp.fill(str(UNMASKED_X))
                    xp.press("Tab")
                    page.locator("#native-placement-save").click()
                    expect(page.locator("#native-project-report :is(input,textarea)").first).to_have_value(
                        "Actor-/Costume-Daten geändert und validiert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual_raw = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual_raw) == target
                download(page, "native-game-export-button", "native-game-export-file", out / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(out / f"chrome-{width}-failure.png"), timeout=10000)
                (out / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    verify(out)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
