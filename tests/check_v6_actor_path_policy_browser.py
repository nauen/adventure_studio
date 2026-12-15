"""Author three comparable paths at the edge of a visible Station 7 walkbox."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_actor_paths import ACTOR_FOLLOW_PATH_KIND, ACTOR_FREE_PATH_KIND, ActorPathPolicyStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from gradio_browser_v6_costume_preload import download, open_project, select

ROOM, OBJECT, ACTOR = "Service", "StatusPanel", "SpeakerTechnician"
CASES = (("Open", None), ("Pull", ACTOR_FREE_PATH_KIND), ("Close", ACTOR_FOLLOW_PATH_KIND))
X, Y = 128, 45


def configure(page, kind, number):
    dropdown = page.locator("#native-action-kind [role=combobox]")
    dropdown.click()
    dropdown.fill("")
    dropdown.press_sequentially(kind)
    page.get_by_role("option", name=kind, exact=True).click()
    expect(dropdown).to_have_value(kind)
    select(page, "native-action-actor", ACTOR)
    if kind == "Actor laufen lassen":
        for tag, value in (("x", X), ("y", Y)):
            number = page.locator(f"#native-action-{tag} input")
            number.fill(str(value))
            number.press("Tab")
    page.locator("#native-action-add").click()
    expect(page.locator("#native-action-steps textarea")).to_have_value(
        re.compile(rf"^{number}\..*{re.escape(ACTOR)}", re.M))


def verify(path):
    _, raw = parse_studio_project(path.read_text())
    project = parse_document(raw)
    for verb, kind in CASES:
        seq, = (seq for seq in project.interaction_sequences
                if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, OBJECT, verb))
        if kind is not None:
            assert seq.steps[0] == ActorPathPolicyStep(ACTOR, kind == ACTOR_FOLLOW_PATH_KIND)
        walking = seq.steps[1 if kind is not None else 0]
        assert (walking.actor_id, walking.x, walking.y) == (ACTOR, X, Y)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, desktop, mobile = (output / name for name in ("seed.studio.json", "desktop.studio.json", "phone.studio.json"))
    with TemporaryDirectory() as work:
        seed.write_text(author_project(EXAMPLE.read_text(), Path(work)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, start, saved in ((1440, seed, desktop), (430, desktop, mobile)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, start, width == 430)
                select(page, "native-hotspot", OBJECT)
                if width == 1440:
                    for verb, default in CASES:
                        select(page, "native-action-verb", verb)
                        kinds = (default, "Actor laufen lassen", "Auf Actor warten") if default else (
                            "Actor laufen lassen", "Auf Actor warten")
                        for number, kind in enumerate(kinds, 1):
                            configure(page, kind, number)
                download(page, "studio-project-save", "studio-project-download", saved)
                verify(saved)
                download(page, "native-game-export-button", "native-game-export-file", output / f"{width}.zip")
            except Exception:
                try:
                    page.screenshot(path=str(output / f"failure-{width}.png"), timeout=5000)
                except Exception:
                    pass
                raise
            finally:
                page.context.close()
        browser.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    assert (output / "1440.zip").read_bytes() == (output / "430.zip").read_bytes()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
