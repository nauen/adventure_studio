"""Recover a real animated costume, edit and assign it, and replay the Studio build."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import add_recovered_costume, set_actor_costume, set_costume_animation
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

NAME = "WiederverwendetePilotin"
COSTUME = "room-2/COST-2"
PALETTE = "room-5/room/PALS-3"
ARTIFACT_SHA = "78d3c3c3707920774aeac6d59bc93047741fafa9c5143689b267ff33b52942fd"
ARCHIVE_SHA = "12475b66ad91bb0505d1d7513dc8359d4353d5df72fdd4ad05171ecbbb8e52a8"


def by_direction(document):
    # The visual reorder edits a track in place; the form service may move
    # the edited direction to the end of the tuple. Native slots use names.
    def sorted_directions(clip):
        return (replace(clip, directions=tuple(sorted(clip.directions, key=lambda pose: pose.direction)))
                if clip.name == "walk" else clip)
    return replace(document, costumes=tuple(
        replace(c, animations=tuple(map(sorted_directions, c.animations))) if c.name == NAME else c
        for c in document.costumes))


def grouped_reference_source(story, raw):
    # A test-fixture label only: the existing Pilot keeps group 24 and its
    # gesture. The new COST has the same gesture named Animation11 (no source
    # names are stored). Keep the reference sequence name compatible so the
    # real UI can switch costumes atomically without orphaning an action.
    doc = parse_document(raw)
    actor = next(a for a in doc.actors if a.id == "SpeakerPilot")
    prior = next(c for c in doc.costumes if c.name == actor.costume)
    renamed = replace(prior, animations=tuple(
        replace(a, name="Animation11") if a.name == "gesture" else a for a in prior.animations
    ))
    def replace_step(step):
        return replace(step, animation="Animation11") if (
            getattr(step, "actor_id", None) == actor.id
            and getattr(step, "animation", None) == "gesture"
        ) else step
    updated = replace(doc, costumes=tuple(renamed if c == prior else c for c in doc.costumes),
                      interaction_sequences=tuple(replace(s, steps=tuple(map(replace_step, s.steps)))
                                                  for s in doc.interaction_sequences))
    raw = canonical_json(updated)
    parse_document(raw)
    return raw


def author(evidence, output, author_only=False, *, classic_file=None, linked=False):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select

    assert sha256(evidence.read_bytes()).hexdigest() == ARTIFACT_SHA
    source, saved = (output / name for name in ("station.studio.json", "recovered.studio.json"))
    archive, costume, palette = (output / name for name in ("original.zip", "pilot.cost", "airlock.pals"))
    with ZipFile(evidence) as package:
        archive.write_bytes(package.read("normal.zip"))
        source.write_bytes(package.read("station-existing.studio.json"))
    assert sha256(archive.read_bytes()).hexdigest() == ARCHIVE_SHA
    assets = {row.key: row.data for row in inspect_export(archive)}
    costume.write_bytes(assets[COSTUME] if classic_file is None else classic_file.read_bytes())
    palette.write_bytes(assets[PALETTE])
    if classic_file is not None:
        from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture

        # The loose source file carries source palette indices, unlike the
        # linked baseline costume. Verify the matched input before launching
        # Chrome, and upload the real indexed BMP through the normal picker.
        original_palette = read_costume_palette(assets[PALETTE])
        palette = classic_file.with_suffix(".bmp")
        source_palette = read_costume_palette(palette.read_bytes())
        assert all(
            read_costume_picture(assets[COSTUME], 0, i).preview(original_palette).tobytes()
            == read_costume_picture(costume.read_bytes(), 0, i).preview(source_palette).tobytes()
            for i in (0, 1, 2)
        )
    story, raw = parse_studio_project(source.read_text())
    if classic_file is not None:
        raw = grouped_reference_source(story, raw)
        source.write_text(canonical_studio_project(story, raw))
    walk_group = 8 if classic_file is None else 2
    target = add_recovered_costume(raw, NAME, str(costume), str(palette))
    target = set_costume_animation(target, NAME, "walk", walk_group, "E", "Bild0_1,Bild0_0", True)
    target = set_actor_costume(target, "SpeakerPilot", NAME)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **({"executable_path": os.environ["STUDIO_TEST_CHROMIUM"]} if "STUDIO_TEST_CHROMIUM" in os.environ
               else {"channel": "chrome"}), headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, path in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            report = page.locator("#native-project-report :is(textarea,input)").first
            try:
                open_project(page, path, width == 430)
                if width == 1440:
                    if linked:
                        source_widget = page.locator("#linked-costume-archive")
                        source_widget.locator("input[type=file]").set_input_files(str(archive))
                        expect(source_widget.get_by_text(archive.name, exact=False).first).to_be_visible()
                        page.locator("#linked-costume-load").click()
                        for element, pattern in (("choice", r"^Kostüm 2 · abgelegt in Raum 2"),
                                                 ("palette", r"^Raum 5(?: |$)")):
                            widget = page.locator(f"#linked-costume-{element}")
                            widget.get_by_role("combobox").click()
                            widget.get_by_role("option", name=re.compile(pattern)).click()
                        page.locator("#linked-costume-name :is(input,textarea)").fill(NAME)
                        page.locator("#linked-costume-preview").click()
                        expect(page.locator("#linked-costume-note")).to_contain_text(f"{NAME}: 3 Bilder")
                        expect(page.locator("#linked-costume-image img").first).to_be_visible()
                        expect(page.locator("#linked-costume-apply")).to_be_enabled()
                        page.locator("#linked-costume-apply").click()
                    else:
                        page.locator("#native-costume-view-source input[type=file]").set_input_files(str(costume))
                        page.locator("#native-costume-view-palette input[type=file]").set_input_files(str(palette))
                        field = page.locator("#native-costume-recovery-name :is(input,textarea)").first
                        field.fill(NAME)
                        save = page.locator("#native-costume-recovery-save")
                        expect(save).to_be_enabled()
                        save.click()
                    expect(report).to_have_value("Actor-/Costume-Daten geändert und validiert")
                select(page, "native-costume-select", NAME)
                select(page, "native-animation-direction", "E")
                select(page, "native-timeline-animation", "walk")
                if width == 1440:
                    expect(page.locator("#native-timeline-step input")).to_have_value("1. Bild0_0")
                    # Open selects the first step. Move it right directly:
                    # an extra gallery select competes with the queued timeline
                    # refresh and could reset selection to the first step.
                    page.locator("#native-timeline-right").click()
                    expect(report).to_have_value("Schritt nach rechts verschoben.")
                    expect(page.locator("#native-timeline-step input")).to_have_value("1. Bild0_1")
                    select(page, "native-room", "Airlock")
                    select(page, "native-action-actor", "SpeakerPilot")
                    page.get_by_role("button", name="Ausgewähltem Actor diese Costume zuweisen").click()
                    expect(report).to_have_value("Actor-/Costume-Daten geändert und validiert")
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, saved_raw = parse_studio_project(saved.read_text())
                    assert saved_story == story and by_direction(parse_document(saved_raw)) == by_direction(parse_document(target))
                else:
                    expect(page.locator("#native-timeline-step input")).to_have_value("1. Bild0_1")
                    if linked:
                        reopened = output / "phone.studio.json"
                        download(page, "studio-project-save", "studio-project-download", reopened)
                        assert reopened.read_bytes() == saved.read_bytes()
                if not author_only:
                    download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        browser.close()


def native(output, *, classic_groups=False):
    from adventure_studio.scumm_costume_tracks import read_costume_tracks
    from adventure_studio.scumm_costume_view import read_costume_palette, read_costume_picture
    from adventure_studio.scumm_station_probe import run as station
    from check_v6_named_native_inspection import extract

    package = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == package.read_bytes()
    source = (output / "pilot.cost").read_bytes()
    source_palette = output / ("classic-pilot.bmp" if classic_groups else "airlock.pals")
    palette = read_costume_palette(source_palette.read_bytes())
    original = [read_costume_picture(source, 0, i).preview(palette).tobytes() for i in (0, 1, 2)]
    assert len(set(original)) == 3
    walk, gesture = (2, 11) if classic_groups else (8, 24)
    rows = inspect_export(package)
    room_palette, = (read_costume_palette(row.data) for row in rows
                     if row.room == 5 and row.tag == "PALS" and row.in_room)
    rebuilt = None
    for row in rows:
        if row.tag != "COST":
            continue
        def track(slot):
            t, = read_costume_tracks(row.data, slot)
            return [read_costume_picture(row.data, t.limb, i).preview(room_palette).tobytes() for i in t.commands], t.loop
        try:
            if (track(walk * 4 + 1) == ([original[1], original[0]], True)
                and track(walk * 4) == (original[:2], True)
                and track(gesture * 4 + 1) == ([original[2]], False)):
                rebuilt = row.key
                break
        except ValueError:
            continue
    assert rebuilt is not None, "Edited east walk and unedited west/gesture were not in the native build"
    game = extract(package, output / "native-game")
    result = station(game, output / "native-station", game / "project.json")
    assert result["passed"] and result["native_both_endings_same_visible_consequence"] and result["native_checkpoint_unchanged"]
    (output / "recovery-evidence.json").write_text(json.dumps({
        "passed": True, "native_costume": rebuilt, "desktop_mobile_identical": True,
        "edited_east_walk": True, "west_and_gesture_unchanged": True, "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(package.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    if "--native" in sys.argv[3:]:
        native(output, classic_groups="--classic-groups" in sys.argv[3:])
    else:
        custom = next((Path(arg.split("=", 1)[1]) for arg in sys.argv[3:]
                       if arg.startswith("--classic-source=")), None)
        author(Path(sys.argv[1]), output, "--author-only" in sys.argv[3:], classic_file=custom,
               linked="--linked" in sys.argv[3:])
