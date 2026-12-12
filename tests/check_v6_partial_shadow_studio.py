"""Author a single affected palette slot and export the same project in both viewports."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_shadow import ACTOR_SHADOW_ON_KIND, ROOM_SHADOW_KIND, RoomShadowStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_steps
from check_v6_live_action_bar import download_game
from gradio_browser_v6_costume_preload import download, open_project, select
from gradio_browser_v6_room_shadow import ACTOR, ROOM, PANEL, fixture


def with_witness_surface():
    story, raw = fixture()
    doc = parse_document(raw)
    room = next(item for item in doc.rooms if item.name == ROOM)
    pixels = bytearray(room.pixels)
    width = room.geometry.room_width
    # Surface under the already-authored standing actor. The split goes
    # through its body; no object, route or interaction is moved.
    for y in range(60, 86):
        pixels[y * width + 20:y * width + 32] = bytes([5]) * 12
        assert set(pixels[y * width + 32:y * width + 44]) == {10}
    surface = replace(room, pixels=bytes(pixels), authored_background=True)
    raw = canonical_json(replace(doc, rooms=tuple(surface if item == room else item for item in doc.rooms)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_SHADOW_KIND,
                               None, None, None, None, 0, 16, "S", "256, 256, 256")
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_SHADOW_ON_KIND,
                               ACTOR, None, None, None)
    verify = parse_document(raw)
    assert next(item for item in verify.rooms if item.name == ROOM).pixels == bytes(pixels)
    return story, raw


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    seed, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "partial-shadow.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = with_witness_surface()
    seed.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source, archive in ((1440, seed, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)

                def field(id):
                    return page.locator(f"#{id} input:not([type=hidden]), #{id} textarea")

                if width == 1440:
                    select(page, "native-hotspot", PANEL)
                    select(page, "native-action-verb", "Close")
                    select(page, "native-action-kind", ROOM_SHADOW_KIND)
                    for name, value in (("native-action-x", "9"), ("native-action-y", "9"),
                                        ("native-action-subtitle", "128, 128, 128"),
                                        ("native-shadow-first", "5"), ("native-shadow-last", "5")):
                        widget = field(name)
                        expect(widget).to_be_visible()
                        widget.fill(value)
                        widget.press("Tab")
                    page.locator("#native-action-add").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile("Vergleich 9–9.*betroffen: 5–5"))
                    download(page, "studio-project-save", "studio-project-download", saved)
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    _, raw = parse_studio_project(saved.read_text())
                    number, summary = next((i, text) for i, text in enumerate(sequence_steps(raw, f"{ROOM}|{PANEL}|Close"), 1)
                                           if text.startswith(ROOM_SHADOW_KIND))
                    select(page, "native-action-step-pick", f"{number}. {summary}")
                    expect(field("native-shadow-first")).to_have_value("5")
                    expect(field("native-shadow-last")).to_have_value("5")
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
    _, exported = parse_studio_project(saved.read_text())
    actual = [step for sequence in parse_document(exported).interaction_sequences
              if (sequence.room, sequence.hotspot_id, sequence.verb) == (ROOM, PANEL, "Close")
              for step in sequence.steps if isinstance(step, RoomShadowStep)]
    assert actual == [RoomShadowStep(128, 128, 128, 9, 9, (5, 5))]
    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as linked:
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "browser-partial-shadow.json").write_text(json.dumps({
        "linked_sha256": hashes, "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
