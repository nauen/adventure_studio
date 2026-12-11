"""Two figures can have independent starting poses in the normal figures tool."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import set_actor_initial_animation
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download, open_project, select

ORIGINAL = "2db75b9690869568218596256900cc90b30773356b3f7b737e282f013a08f0a7"
TECH, MASK = "SpeakerTechnician", "Maskenprobe"
PICKER = "native-placement-actor"
FORM = "native-actor-start-animation"


def run(evidence, out):
    out.mkdir(parents=True, exist_ok=True)
    source, saved = (out / n for n in ("original.studio.json", "edited.studio.json"))
    with ZipFile(evidence) as package:
        linked = package.read("game-430.zip")
        assert sha256(linked).hexdigest() == ORIGINAL
        source.write_bytes(package.read("layout.studio.json"))

    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    expected = parse_document(set_actor_initial_animation(raw, TECH, "gesture"))
    assert next(a for a in original.actors if a.id == TECH).initial_animation != "gesture"
    assert next(a for a in original.actors if a.id == MASK).initial_animation == "walk"

    expect.set_options(timeout=60000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        for width, start in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            summary = page.locator("#native-actor-start-context")
            field = page.locator(f"#{FORM} [role=combobox]")
            report = page.locator("#native-project-report :is(input,textarea)").first
            try:
                open_project(page, start, width == 430)

                def choose_figure(name):
                    select(page, PICKER, name)
                    expect(summary).to_have_text(f"Startanimation für {name}")
                    bounds = field.bounding_box()
                    assert bounds and 0 <= bounds["x"] and bounds["x"]+bounds["width"] <= width+1

                def check_mask():
                    choose_figure(MASK)
                    expect(field).to_have_value("walk")
                    field.click()
                    options = page.locator(f"#{FORM} [role=listbox]").get_by_role("option")
                    expect(options).to_have_count(2)
                    expect(options.filter(has_text="Keine Startanimation")).to_have_count(1)
                    expect(page.locator(f"#{FORM}").get_by_role("option", name="gesture", exact=True)).to_have_count(0)
                    field.press("Escape")

                check_mask()
                choose_figure(TECH)
                if width == 1440:
                    select(page, FORM, "gesture")
                    page.locator("#native-actor-start-save").click()
                    expect(report).to_have_value(f"Startanimation für {TECH} gespeichert.")
                    check_mask()
                    choose_figure(TECH)
                    expect(field).to_have_value("gesture")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(saved_raw) == expected
                else:
                    expect(field).to_have_value("gesture")
                    check_mask()
            except Exception:
                page.screenshot(path=str(out / f"chrome-{width}-failure.png"), timeout=10000)
                (out / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()
    (out / "start-animation-result.json").write_text(json.dumps({
        "passed": True, "script": "gesture", "changed_actor": TECH, "unchanged_actor": MASK,
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
