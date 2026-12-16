"""A real classic iMUSE stop preserves a separate effect; legacy full stop does not."""

from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_music_stop_all import STOP_ALL_MUSIC_KIND, StopAllMusicStep
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_music_bus_stop_scenario import FREQUENCIES, PANEL, ROOM, seed

LINKED = "project.json", "tentacle.000", "tentacle.001"


def prove_model(raw):
    doc = parse_document(raw)
    [opened] = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close")]
    assert opened.steps == (StopAllMusicStep(),)


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from check_v6_live_action_bar import download_game
    from gradio_browser_v6_costume_preload import download, open_project, select

    output.mkdir(parents=True, exist_ok=True)
    source, saved, desktop, mobile = (
        output / name for name in ("seed.studio.json", "music-stop.studio.json", "desktop.zip", "adventure.zip")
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
            try:
                open_project(page, entry, width == 430)
                select(page, "native-hotspot", PANEL)
                report = page.locator("#native-action-steps textarea")
                if width == 1440:
                    select(page, "native-action-verb", "Close")
                    actions = page.locator("#native-action-kind")
                    action_field = actions.get_by_role("combobox")
                    action_field.click(no_wait_after=True)
                    entry = actions.get_by_role("option").filter(has_text=STOP_ALL_MUSIC_KIND)
                    if not entry.count():
                        action_field.press("Control+a")
                        action_field.press_sequentially(STOP_ALL_MUSIC_KIND, delay=8)
                    entry.click(no_wait_after=True)
                    expect(action_field).to_have_value(STOP_ALL_MUSIC_KIND)
                    page.locator("#native-action-add").click()
                    expect(report).to_have_value(re.compile(re.escape(STOP_ALL_MUSIC_KIND)))
                    download(page, "studio-project-save", "studio-project-download", saved)
                    saved_story, native = parse_studio_project(saved.read_text())
                    assert saved_story == story and parse_document(native).rooms == parse_document(raw).rooms
                    prove_model(native)
                else:
                    select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / Close [sonst/immer]")
                    expect(report).to_have_value(re.compile(re.escape(STOP_ALL_MUSIC_KIND)))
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
    (output / "browser-stop-music.json").write_text(json.dumps({
        "passed": True, "reopen_width": 430, "linked_sha256": hashes,
        "archive_sha256": sha256(mobile.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


def observe(output, process):
    from adventure_studio.scumm_station_probe import PANELS
    from replay_station_cue_capture import VERBS
    from station_named_music_pcm import measure_window

    pcm = output / "station-alarm.raw"
    rate = 44100
    size = lambda: pcm.stat().st_size if pcm.exists() else 0
    effect_frequency = FREQUENCIES[-1]

    def click(verb):
        x, y = PANELS["status"][2]
        run(["xdotool", "mousemove", *map(str, VERBS[verb]), "sleep", ".15", "mousedown", "1",
             "sleep", ".15", "mouseup", "1", "sleep", ".25", "mousemove", str(x), str(y),
             "sleep", ".15", "mousedown", "1", "sleep", ".15", "mouseup", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def capture():
        start = size() // 4 * 4
        time.sleep(.65)
        assert process.poll() is None
        raw = pcm.read_bytes()[start:size() // 4 * 4]
        duration = len(raw) / (rate * 4)
        assert duration >= .25
        original = measure_window(raw, 0, duration, frequencies=FREQUENCIES)
        effect = measure_window(raw, 0, duration, frequencies=(effect_frequency * 11111 / 11025,))[0]
        return (*original[:2], max(original[2], effect))

    baseline = capture()

    def start_audible_mix():
        # A click can be dropped while changing rooms. Never interpret a
        # subsequent silent window as a stop until all three sounds were
        # actually measured from a real click in this same play session.
        for _ in range(3):
            click("Open")
            time.sleep(.55)
            tones = capture()
            if all(p > max(130, 4 * floor) for p, floor in zip(tones, baseline)):
                return tones
        raise AssertionError(f"Native play did not start two tracks and the VOC: {tones}")

    before = start_audible_mix()
    click("Close")
    time.sleep(.38)
    music_stop = capture()
    time.sleep(4)
    again = start_audible_mix()
    click("Pull")
    time.sleep(.38)
    all_stop = capture()

    for i, floor in enumerate(baseline):
        assert min(before[i], again[i]) > max(130, 4 * floor), (baseline, before, again)
        assert all_stop[i] < max(floor + 25, .20 * again[i]), all_stop
    for i in (0, 1):
        assert music_stop[i] < max(baseline[i] + 25, .20 * before[i]), music_stop
    assert music_stop[2] > .40 * before[2], music_stop
    return dict(baseline=baseline, before=before, music_stop=music_stop, again=again, all_stop=all_stop)


def native(output):
    from adventure_studio.scumm_station_probe import run as play_station

    meta = json.loads((output / "browser-stop-music.json").read_text())
    archive, saved, desktop = (output / f for f in ("adventure.zip", "music-stop.studio.json", "desktop.zip"))
    assert meta["passed"] and sha256(saved.read_bytes()).hexdigest() == meta["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"] and desktop.read_bytes() == archive.read_bytes()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
        for name in (*LINKED, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    point = play_station(game, output / "stop-music", game / "project.json", service_observer=observe, service_check_only=True)
    assert point["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-stop-music.json").write_text(json.dumps({
        **meta, **point["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"browser": browser, "native": native}[sys.argv[1]](Path(sys.argv[2]))
