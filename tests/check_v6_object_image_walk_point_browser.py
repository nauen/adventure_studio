"""Choose two points on the normal room image and preserve them when reopening."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select
from replay_v6_object_image_walk_point import fixture, ROOM, PANEL


def click_room_point(page, x, y):
    image = page.locator("#native-object-walk-preview img").first
    expect(image).to_be_visible()
    image.scroll_into_view_if_needed()
    width, height = image.evaluate("(img) => [img.naturalWidth, img.naturalHeight]")
    box = image.bounding_box()
    assert width == 320 and height == 200 and box
    image.click(position={"x": (x + .5) * box["width"] / width,
                          "y": (y + .5) * box["height"] / height})


def verify(path):
    story, raw = parse_studio_project(path.read_text())
    room, = (r for r in parse_document(raw).rooms if r.name == ROOM)
    obj, = (o for o in room.hotspots if o.id == PANEL)
    assert obj.image_walk_points == ((1, -8, 60), (4, 140, 60)), obj.image_walk_points


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, mobile = (output / name for name in ("seed.studio.json", "saved.studio.json", "mobile.studio.json"))
    with TemporaryDirectory() as work:
        story, raw = fixture(Path(work))
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, stored in ((1440, seed, saved), (430, saved, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-object-walk-point textarea, #native-object-walk-point input")
                expect(report).to_have_value("Bild 1: 56, 40" if width == 1440 else "Bild 1: 48, 100")
                for state, x in ((1, 48), (4, 196)):
                    select(page, "native-object-walk-image", f"Bild {state}")
                    if width == 1440:
                        click_room_point(page, x, 100)
                    expect(report).to_have_value(f"Bild {state}: {x}, 100")
                download(page, "studio-project-save", "studio-project-download", stored)
                verify(stored)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"failure-{width}.png"), timeout=10000)
                (output / f"failure-{width}.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.close()
        browser.close()
    assert saved.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
