"""One real editor/export/replay witness: read the screen after moving a figure."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from adventure_studio.scumm_playfield_pixel import PLAYFIELD_PIXEL_VALUE
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    WAIT_ACTOR_REDRAW_KIND, append_sequence_step, compose_story_project, replace_sequence_step,
    sequence_steps,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, ACTOR = "Service", "StatusPanel", "SpeakerRobot"
POINT, VAR = (288, 117), "RedrawIndex"
ORIGINAL, AWAY = (288, 135), (144, 135)
IDENTITY = f"{ROOM}|{PANEL}|Close"
EDGE_ID = f"{ROOM}|AlarmPanel|Close"
EDGE_ACTOR = "ServiceBeacon"
EDGE_WAIT = 2
EDGE_MESSAGE = "SYNC READY"

FILES = ("tentacle.000", "tentacle.001", "project.json", "story.json", "game-goal.json")


def project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, position in (("Open", ORIGINAL), ("Close", ORIGINAL), ("Pull", AWAY)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor versetzen", ACTOR, None, None, None, *position)
        if verb == "Close":
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Auf Actor warten", ACTOR, None, None, None)
    for verb in ("LookAt", "Open", "Close"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, PLAYFIELD_PIXEL_VALUE,
                                   None, None, "var:" + VAR, None, *POINT)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   "var:" + VAR, "", None, None, 100, 54, subtitle="Index: ")
    expected = replace_sequence_step(raw, IDENTITY, 1, WAIT_ACTOR_REDRAW_KIND, ACTOR, None, None, None)
    if os.environ.get("CHECK_REDRAW_LOOP") != "1":
        return story, raw, expected
    from adventure_studio.scumm_costume_probe import gesture_fixture
    from adventure_studio.scumm_project import canonical_json
    from adventure_studio.studio_actors import add_actor
    from adventure_studio.studio_sequences import ACTOR_ANIM_CADENCE_KIND
    base = gesture_fixture()
    palette = list(base.palette)
    colors = ((244, 224, 52), (226, 98, 107), (162, 55, 246))
    palette[20:23] = colors
    poses = tuple(replace(f, pixels=bytes([4 + i]) * len(f.pixels)) for i, f in enumerate(base.frames))
    gesture = base.animations[-1]
    loop = replace(gesture.directions[0], commands=("Pose0", "Pose1", "Pose2"), loop=True)
    costume = replace(base, name="ServiceBeaconCostume", palette=tuple(palette), frames=poses,
                      animations=(*base.animations[:-1], replace(gesture, directions=(loop,))))
    doc = parse_document(raw)
    raw = canonical_json(replace(doc, costumes=(*doc.costumes, costume)))
    raw = add_actor(raw, EDGE_ACTOR, costume.name, ROOM, 232, 118, "S", "Signalgeber")
    for action, animation, amount, message in (
        (ACTOR_ANIM_CADENCE_KIND, None, 1, None),
        ("Actor animieren", "gesture", None, None),
        ("Auf Actor warten", None, None, None),
        ("Raummeldung anzeigen", None, None, EDGE_MESSAGE),
    ):
        raw = append_sequence_step(raw, ROOM, "AlarmPanel", "Close", action,
                                   EDGE_ACTOR if message is None else None, animation, None, amount,
                                   100 if message else None, 54 if message else None, subtitle=message)
    expected = replace_sequence_step(raw, IDENTITY, 1, WAIT_ACTOR_REDRAW_KIND, ACTOR, None, None, None)
    expected = replace_sequence_step(expected, EDGE_ID, EDGE_WAIT, WAIT_ACTOR_REDRAW_KIND, EDGE_ACTOR,
                                     None, None, None)
    return story, raw, expected


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    story, raw, expected = project()
    entry, saved = (output / name for name in ("seed.studio.json", "redraw.studio.json"))
    entry.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, source in ((1440, entry), (430, saved)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())
            try:
                open_project(page, source, width == 430)
                scenarios = [(PANEL, IDENTITY, 1, ACTOR)]
                if os.environ.get("CHECK_REDRAW_LOOP") == "1":
                    scenarios.append(("AlarmPanel", EDGE_ID, EDGE_WAIT, EDGE_ACTOR))
                for panel, identity, slot, actor_id in scenarios:
                    select(page, "native-hotspot", panel)
                    select(page, "native-condition-sequence", f"{ROOM} / {panel} / Close [sonst/immer]")
                    picker = "native-action-step-pick"
                    if width == 1440:
                        select(page, picker, f"{slot+1}. {sequence_steps(raw, identity)[slot]}")
                        menu = page.locator("#native-action-kind")
                        action = menu.get_by_role("combobox")
                        action.click()
                        action.fill(WAIT_ACTOR_REDRAW_KIND)
                        menu.get_by_role("option", name=WAIT_ACTOR_REDRAW_KIND, exact=True).click()
                        actor = page.locator("#native-action-actor [role=combobox]")
                        expect(actor).to_be_visible()
                        select(page, "native-action-actor", actor_id)
                        page.locator("#native-action-replace").click()
                    expect(page.locator("#native-action-steps textarea")).to_have_value(
                        re.compile(rf"{slot+1}\. " + re.escape(sequence_steps(expected, identity)[slot])))
                    select(page, picker, f"{slot+1}. {sequence_steps(expected, identity)[slot]}")
                    expect(page.locator("#native-action-kind [role=combobox]")).to_have_value(WAIT_ACTOR_REDRAW_KIND)
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, actual = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(actual) == parse_document(expected)
                download_game(page, output / f"{width}.zip")
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                (output / f"chrome-{width}-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                page.context.close()
        app.close()

    assert sha(output / "430.zip") == sha(output / "1440.zip")
    with ZipFile(output / "430.zip") as linked:
        assert parse_document(linked.read("project.json").decode()) == parse_document(compose_story_project(story, expected))
        files = {f: sha256(linked.read(f)).hexdigest() for f in FILES}
    (output / "browser-redraw.json").write_text(json.dumps({
        "same_export_sha256": sha(output / "430.zip"), "linked_sha256": files, "point": POINT,
    }, indent=2) + "\n")


def observe(output, process):
    from PIL import ImageChops, ImageGrab
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_authored_animation_marker import click
    from replay_station_cue_capture import VERBS

    notice = (388, 277, 829, 336)
    position = (192 + 2 * POINT[0], 184 + 2 * POINT[1])

    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def act(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(label, ready):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            image = frame()
            if ready(image):
                return image
            time.sleep(.04)
        frame().save(output / f"{label}-missing.png")
        raise AssertionError(label)

    def message(verb, label):
        before = frame().crop(notice)
        act(verb)

        def changed(image):
            return sum(ImageChops.difference(image.crop(notice), before).convert("L").histogram()[35:])
        shot = await_frame(label, lambda image: changed(image) >= 100)
        shot.save(output / f"{label}.png")
        await_frame(label + "-clear", lambda image: changed(image) < 20)
        return shot.crop(notice)

    actor_rgb = frame().getpixel(position)
    visible = message("LookAt", "visible-actor-reference")
    act("Pull")
    background = await_frame("empty-target", lambda img: img.getpixel(position) != actor_rgb).getpixel(position)
    empty = message("LookAt", "empty-target-reference")
    unguarded = message("Open", "unguarded-read")
    await_frame("actor-returned-without-wait", lambda img: img.getpixel(position) == actor_rgb)
    act("Pull")
    await_frame("empty-before-wait", lambda img: img.getpixel(position) == background)
    guarded = message("Close", "guarded-read")
    await_frame("actor-returned-after-wait", lambda img: img.getpixel(position) == actor_rgb)

    equal = lambda one, two: ImageChops.difference(one, two).getbbox() is None
    assert not equal(visible, empty), "Choose a pixel with two distinct palette indices"
    assert equal(unguarded, empty), "The control already sees the new image or sampled a different pixel"
    assert equal(guarded, visible), "The wait did not make the new sprite available to the following action"
    report = {"sprite_rgb": actor_rgb, "background_rgb": background, "control_reads_old_image": True,
              "redraw_reads_new_image": True}
    if os.environ.get("CHECK_REDRAW_LOOP") == "1":
        # A visible cycle must continue while the next action is released.
        before = frame()
        click(VERBS["Close"])
        click(PANELS["alarm"][2])
        run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)
        colors, next_action = set(), False
        for i in range(120):
            shot = frame()
            pixel = shot.getpixel((192 + 2 * 232, 184 + 2 * 107))
            colors.add(pixel)
            change = ImageChops.difference(shot.crop(notice), before.crop(notice)).convert("L").histogram()
            if not next_action and sum(change[35:]) >= 100:
                next_action = True
                shot.save(output / "loop-following-notice.png")
            if next_action and len(colors) >= 2:
                break
            if i % 20 == 0:
                shot.save(output / f"loop-control-{i:03}.png")
            time.sleep(.035)
        assert len(colors) >= 2, f"Loop fixture never visibly animated at the measured point: {colors}"
        assert next_action, "The active animation loop blocked the following action"
        report.update(loop_sample_colors=sorted(colors), loop_following_action_ran=next_action)
    return report



def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-redraw.json").read_text())
    assert sha(output / "1440.zip") == sha(output / "430.zip") == meta["same_export_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(output / "430.zip") as linked:
        for name in FILES:
            (game / name).write_bytes(linked.read(name))
    assert {name: sha(game / name) for name in FILES} == meta["linked_sha256"]
    watched = play_station(game, output / "redraw", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert watched["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-redraw.json").write_text(json.dumps({
        **meta, **watched["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
