"""Normal Studio authoring and actual classic COST-triggered audio in stock ScummVM."""

from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_costume_tracks import read_costume_tracks
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_costume_sound_cues_scenario import ACTIONS, ACTOR, COSTUME, DIRECTION, PANEL, SOUNDS, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    actor = next(a for a in doc.actors if a.id == ACTOR)
    assert [(b.slot, b.sound_id) for b in actor.costume_sounds] == [(n, a[0]) for n, a in SOUNDS.items()]
    costume = next(c for c in doc.costumes if c.name == COSTUME)
    for _, name, _, slot in ACTIONS:
        direction = next(d for a in costume.animations if a.name == name for d in a.directions
                         if d.direction == DIRECTION)
        expected = ("Pose0", "Pose0", "Pose0") if slot is None else ("Pose0", "Pose0", f"SOUND({slot})", "Pose0")
        assert direction.commands == expected and not direction.loop


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "costume-sound.studio.json", "desktop.zip", "adventure.zip")
    )
    story, raw = seed()
    source.write_text(canonical_studio_project(story, raw))
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width, entry, archive in ((1440, source, desktop), (430, saved, mobile)):
            page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
            page.set_default_timeout(60000)
            for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                page.route(f"https://{host}/**", lambda route: route.abort())

            def choose(widget, label):
                control = page.locator("#" + widget)
                field = control.get_by_role("combobox")
                expect(field).to_be_visible()
                if field.input_value() == label:
                    return
                field.click(no_wait_after=True)
                option = control.get_by_role("option").filter(has_text=label)
                if not option.count():
                    field.press("Control+a")
                    field.press_sequentially(label, delay=8)
                option.click(no_wait_after=True)
                expect(field).to_have_value(label)

            try:
                open_project(page, entry, width == 430)
                choose("native-placement-actor", ACTOR)
                for slot, (sound, _) in SOUNDS.items():
                    choose("native-actor-tone-slot", f"Tonmarke {slot}")
                    if width == 1440:
                        choose("native-actor-tone-asset", sound)
                        page.locator("#native-actor-tone-save").click()
                        expect(page.locator("#native-project-report textarea")).to_have_value(
                            "Actor-/Costume-Daten geändert und validiert")
                    else:
                        expect(page.locator("#native-actor-tone-asset [role=combobox]")).to_have_value(sound)
                choose("native-costume-select", COSTUME)
                choose("native-animation-direction", DIRECTION)
                for _, name, _, slot in ACTIONS:
                    if slot is None:
                        continue
                    choose("native-timeline-animation", name)
                    if width == 1440:
                        choose("native-timeline-command", f"Tonmarke {slot}")
                        page.locator("#native-timeline-append").click()
                    expect(page.locator("#native-animation-commands textarea")).to_have_value(
                        re.compile(re.escape(f"SOUND({slot})")))
                if width == 1440:
                    download(page, "studio-project-save", "studio-project-download", saved)
                    actual_story, native = parse_studio_project(saved.read_text())
                    assert actual_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    prove_model(native)
                download_game(page, archive)
            except Exception:
                page.screenshot(path=str(output / f"chrome-{width}-failure.png"), timeout=10000)
                raise
            finally:
                page.close()
        app.close()

    assert desktop.read_bytes() == mobile.read_bytes()
    with ZipFile(mobile) as bundle:
        prove_model(bundle.read("project.json").decode())
        hashes = {name: sha256(bundle.read(name)).hexdigest() for name in LINKED}
    (output / "browser-costume-sound.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def prove_linked_commands(data):
    image = data.translate(bytes(n ^ 0x69 for n in range(256)))
    candidates = []
    for match in re.finditer(rb"COST", image):
        start = match.start()
        size = int.from_bytes(image[start + 4:start + 8], "big")
        if not 40 <= size <= len(image) - start:
            continue
        chunk = image[start:start + size]
        # Classic COST contains four direction slots per authored native
        # animation number; the compiler's anim @ index is not a slot index.
        direction = {"W": 0, "E": 1, "S": 2, "N": 3}[DIRECTION]
        by_cue = {slot: 4 * index + direction for _, _, index, slot in ACTIONS if slot is not None}
        try:
            a = read_costume_tracks(chunk, by_cue[1])
            b = read_costume_tracks(chunk, by_cue[8])
        except (ValueError, IndexError):
            continue
        if (len(a) == len(b) == 1 and a[0].commands.count(0x71) == b[0].commands.count(0x78) == 1
                and 0x78 not in a[0].commands and 0x71 not in b[0].commands and not a[0].loop and not b[0].loop):
            candidates.append((a[0].commands, b[0].commands))
    [first] = candidates
    return first


def observe(output, process):
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_cue_capture import VERBS
    from station_named_music_pcm import measure_window

    pcm = output / "station-alarm.raw"
    size = lambda: pcm.stat().st_size if pcm.exists() else 0
    frequencies = tuple(f for _, f in SOUNDS.values())
    rate = 44100

    def capture(verb=None):
        start = size() // 4 * 4
        if verb:
            x, y = PANELS[PANEL.removesuffix("Panel").lower()][2]
            run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "click", "1",
                 "sleep", ".25", "mousemove", str(x), str(y), "sleep", ".15", "click", "1",
                 "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(2.2)
        assert process.poll() is None
        raw = pcm.read_bytes()[start:size() // 4 * 4]
        peak = [0.0, 0.0]
        for offset in range(0, len(raw) // (4 * rate) * 10, 1):
            t = offset / 10
            if (t + .2) * rate * 4 > len(raw):
                break
            base = measure_window(raw, t, t + .2, frequencies=frequencies)
            clock_adjusted = measure_window(raw, t, t + .2,
                                            frequencies=tuple(value * 11111 / 11025 for value in frequencies))
            peak = [max(old, normal, shifted) for old, normal, shifted in zip(peak, base, clock_adjusted)]
        return peak

    baseline, silent, first, eighth = capture(), capture("Pull"), capture("Open"), capture("Close")
    for index, observed in enumerate((first, eighth)):
        assert observed[index] > max(160, 4 * baseline[index], 4 * silent[index]), (baseline, silent, first, eighth)
        assert observed[index] > 4 * observed[1 - index], (first, eighth)
    return dict(baseline=baseline, silent=silent, first_cue=first, eighth_cue=eighth)


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-costume-sound.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "costume-sound.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    commands = prove_linked_commands((game / "tentacle.001").read_bytes())
    point = play_station(game, output / "costume-sound", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-costume-sound.json").write_text(json.dumps({
        **meta, **point["service_observation"], "encoded_tracks": commands,
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
