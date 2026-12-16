"""Save and reopen a classic palette shadow authored in the existing form."""

import json
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_shadow import (
    ACTOR_SHADOW_ON_KIND, ACTOR_SHADOW_OFF_KIND, ROOM_SHADOW_KIND, ActorShadowStep, RoomShadowStep,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from gradio_browser_v6_costume_preload import download, open_project, select
from station_live_state_notice_scenario import ROOM, PANEL, seed

ACTOR = "SpeakerTechnician"
ACTIONS = (("Open", ROOM_SHADOW_KIND), ("Open", ACTOR_SHADOW_ON_KIND), ("Close", ACTOR_SHADOW_OFF_KIND))


def digest(data):
    return sha256(data).hexdigest()


def fixture():
    story, raw = seed()
    # Pose changes ensure the real actor is repainted when the shadow switch
    # changes. The tested authoring is the shadow setup, not the existing walk.
    for verb, x in (("Pull", 72), ("Push", 32)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor laufen lassen", ACTOR, None, None, None, x, 85)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Auf Actor warten", ACTOR, None, None, None)
    return story, raw


def verify_fields(raw):
    doc = parse_document(raw)
    panel = {(s.verb, type(step)): step for s in doc.interaction_sequences if s.room == ROOM and s.hotspot_id == PANEL
             for step in s.steps if isinstance(step, (RoomShadowStep, ActorShadowStep))}
    assert panel == {
        ("Open", RoomShadowStep): RoomShadowStep(128, 128, 128, 0, 16),
        ("Open", ActorShadowStep): ActorShadowStep(ACTOR, True),
        ("Close", ActorShadowStep): ActorShadowStep(ACTOR, False),
    }, panel


def run(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game

    output.mkdir(parents=True, exist_ok=True)
    original, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "room-shadow.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = fixture()
    original.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, archive in ((1440, original, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                select(page, "native-hotspot", PANEL)
                for verb, kind in ACTIONS:
                    if width == 1440:
                        select(page, "native-action-verb", verb)
                        select(page, "native-action-kind", kind)
                        if kind == ROOM_SHADOW_KIND:
                            for field, value in (("native-action-x", "0"), ("native-action-y", "16"),
                                                 ("native-action-subtitle", "128, 128, 128")):
                                widget = page.locator(f"#{field} input:not([type=hidden]), #{field} textarea")
                                expect(widget).to_be_visible()
                                widget.fill(value)
                                widget.press("Tab")
                        else:
                            select(page, "native-action-actor", ACTOR)
                        page.locator("#native-action-add").click()
                    else:
                        # Selecting a stored interaction loads its first step
                        # into the editor; do not do that between appends.
                        select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                    expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile(re.escape(kind)))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual, native = parse_studio_project(saved.read_text())
                    assert actual == story and parse_document(native).rooms == parse_document(raw).rooms
                    verify_fields(native)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        verify_fields(bundle.read("project.json").decode())
        hashes = {name: digest(bundle.read(name)) for name in ("project.json", "tentacle.000", "tentacle.001")}
    (output / "browser-room-shadow.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": digest(mobile.read_bytes()), "saved_sha256": digest(saved.read_bytes()),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
