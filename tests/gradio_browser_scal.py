"""Real Chromium SCAL curve authoring and exported JSON acceptance."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from gradio_browser_lighthouse import await_walkbox_selection

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document


def main() -> None:
    evidence = Path(os.environ.get("ADVENTURE_STUDIO_SCAL_EVIDENCE",
                                  "/tmp/studio-scal-evidence"))
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Path(temporary) / "scal-project.json"
        fixture.write_text(
            canonical_json(GameDocument("scal_browser",
                                        (scrolling_fixture(), destination_fixture()))),
            encoding="utf-8")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True,
                                                 args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900},
                                    accept_downloads=True)
            try:
                page.goto("http://127.0.0.1:7860/", wait_until="domcontentloaded",
                          timeout=30000)
                page.get_by_role("tab", name="Native Interaktionsabläufe").click()
                def open_project(path):
                    uploader = page.locator("#native-project-file")
                    clear = uploader.get_by_role("button", name="Clear")
                    if clear.is_visible():
                        clear.click()
                    page.locator("#native-project-file input[type=file]").set_input_files(str(path))

                open_project(fixture)
                report = page.locator(
                    "#native-project-report textarea, #native-project-report input")
                expect(report).to_have_value("Natives Projekt geladen und validiert",
                                             timeout=30000)
                corners = page.locator(
                    "#native-walkbox-corners textarea, #native-walkbox-corners input")
                expect(corners).to_have_value("", timeout=30000)
                await_walkbox_selection(page, "Harbor", 1)
                corners.fill("0,70; 110,70; 110,150; 0,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 1.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-walkbox-index input").fill("2")
                await_walkbox_selection(page, "Harbor", 2)
                expect(corners).to_have_value("", timeout=30000)
                corners.fill("110,70; 639,70; 639,150; 110,150")
                page.locator("#native-walkbox-add").click()
                expect(report).to_have_value(re.compile(r"Walkbox 2.*gespeichert"),
                                             timeout=30000)
                page.locator(
                    "#native-box-routes-connections textarea, #native-box-routes-connections input"
                ).fill("1-2")
                page.locator("#native-box-routes-add").click()
                expect(report).to_have_value(re.compile(r"BOXM-Wege.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-scal-boxes textarea, #native-scal-boxes input").fill("1,2")
                page.locator("#native-scal-add").click()
                expect(report).to_have_value(re.compile(r"SCAL-Kurve 1.*gespeichert"),
                                             timeout=30000)
                page.locator("#native-project-export-button").click()
                link = page.locator("#native-project-export-file a[download]")
                expect(link.first).to_be_visible(timeout=30000)
                with page.expect_download() as downloading:
                    link.first.click()
                saved = evidence / "authored-scal-project.json"
                downloading.value.save_as(str(saved))
                room = next(item for item in parse_document(saved.read_text()).rooms
                            if item.name == "Harbor")
                assert len(room.walkboxes) == 2
                assert room.box_routes[1][2] == 2
                assert room.box_routes[2][1] == 1
                assert [(c.slot, c.scale1, c.y1, c.scale2, c.y2)
                        for c in room.scale_curves] == [(1, 80, 70, 255, 155)]
                assert tuple(b.scale_slot for b in room.walkboxes) == (1, 1)
                page.screenshot(path=str(evidence / "authored-scal.png"), full_page=True)
                (evidence / "result.json").write_text(
                    json.dumps({"native_scal_studio_roundtrip": True,
                                "assigned_boxes": [1, 2],
                                "boxm_routes_preserved": True},
                               indent=2, sort_keys=True) + "\n", encoding="utf-8")
                # Reload the real download and edit the full assignment list.
                # Gradio's populated File component shows the uploaded file,
                # not an active file input. Clear it through the real UI.
                open_project(saved)
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                boxes = page.locator("#native-scal-boxes textarea, #native-scal-boxes input")
                expect(boxes).to_have_value("1,2", timeout=30000)
                requests = []
                found = page.evaluate("""() => {
                    const c = window.gradio_config;
                    const keys = ['native-scal-add', 'native-project-export-button', 'native-scal-boxes'];
                    const ids = c.components.filter(x => keys.includes(x.props.elem_id)).map(x => x.id);
                    return c.dependencies.filter(x => x.targets.some(([id]) => ids.includes(id))).map(x => x.id);
                }""")
                def observe_request(request):
                    if request.method == 'POST' and '/queue/join' in request.url:
                        data = request.post_data_json
                        if data.get('fn_index') in found:
                            requests.append({'fn': data['fn_index'],
                                'fields': [x for x in data.get('data', [])
                                           if x is None or isinstance(x,(int,float)) or (isinstance(x,str) and len(x)<=80)]})
                page.on('request', observe_request)
                page.evaluate("""() => {
                    window.scalProbe = [];
                    const field = id => document.querySelector('#' + id + ' input, #' + id + ' textarea')?.value;
                    window.scalProbeTimer = setInterval(() => {
                        const state = {
                            room: field('native-room'), boxes: field('native-scal-boxes'),
                            saved: field('native-project-report')
                        };
                        const compact = JSON.stringify(state);
                        if (window.scalProbe.at(-1)?.value !== compact) {
                            window.scalProbe.push({t:performance.now(),value:compact});
                        }
                    },35);
                }""")
                try:
                    boxes.fill("1")
                    page.locator("#native-scal-add").click()
                    expect(report).to_have_value(re.compile(r"SCAL-Kurve 1.*gespeichert"), timeout=30000)
                    previous_href = link.first.get_attribute("href") if link.count() else None
                    page.locator("#native-project-export-button").click()
                    expect(link.first).to_be_visible(timeout=30000)
                    if previous_href:
                        expect(link.first).not_to_have_attribute("href", previous_href, timeout=30000)
                    with page.expect_download() as downloading:
                        link.first.click()
                finally:
                    events = page.evaluate("""() => {
                        clearInterval(window.scalProbeTimer); return window.scalProbe;
                    }""")
                    (evidence / "scal-reopen-diagnostic.json").write_text(json.dumps({
                        "inputs": requests, "screen": events,
                    }, indent=2))
                    page.remove_listener('request', observe_request)
                reduced = evidence / "reduced-scal-project.json"
                downloading.value.save_as(str(reduced))
                edited = next(item for item in parse_document(reduced.read_text()).rooms
                              if item.name == "Harbor")
                assert tuple(b.scale_slot for b in edited.walkboxes) == (1, None)
                assert edited.walkboxes[1].scale == 255
                assert edited.box_routes == room.box_routes
                assert edited.scale_curves == room.scale_curves
                open_project(reduced)
                expect(report).to_have_value("Natives Projekt geladen und validiert", timeout=30000)
                expect(boxes).to_have_value("1", timeout=30000)
                page.screenshot(path=str(evidence / "reduced-scal.png"), full_page=True)
                result = json.loads((evidence / "result.json").read_text())
                result["removed_assignment_reopened"] = True
                (evidence / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                                                       encoding="utf-8")
                print("Native SCAL Studio click-path and JSON roundtrip passed")
            except Exception:
                if not page.is_closed():
                    page.screenshot(path=str(evidence / "failure.png"), full_page=True)
                raise
            finally:
                browser.close()


if __name__ == "__main__":
    main()
