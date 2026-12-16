"""Verify automatic cues with native input, graphics and PCM from the Studio ZIP."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _push_terminal, _walk_click
from adventure_studio.scumm_station_probe import PANELS, ROOM_COLORS, close_rgb, run as play_station
from check_station_midi_prepared_audio import read_stereo_s16le
from station_imuse_level_oracle import _tone
from station_parallel_signal_oracle import Sample
from station_room_entry_fixture import ARRIVAL_COLOR, ARRIVAL_FREQUENCY, COMPLETED_COLOR, STOCK_SAMPLE
from station_room_entry_oracle import verify_arrivals

RATE = 44100
DELAY = 3
SETTLE = .45
MIN_ARRIVAL_POWER = 250


def voice_power(audio):
    if not audio.is_file():
        return 0
    size = audio.stat().st_size
    window = RATE // 10 * 4
    if size < window:
        return 0
    with audio.open("rb") as stream:
        stream.seek(size // 4 * 4 - window)
        channels = read_stereo_s16le(stream.read(window), RATE)
    # The VOC's legacy integer time constant shifts the nominal pitch
    # slightly. The separate Station siren has a different fundamental.
    return max(_tone(channel, RATE, ARRIVAL_FREQUENCY + offset)
               for channel in channels for offset in (0, 9, 18))


def arrival_route(game, output, *, look_only=False):
    output.mkdir()
    audio = output / "arrival.raw"
    font = sorted(Path("/usr/share/sounds").rglob("*.sf2"))[0]
    log = (output / "scummvm.log").open("w")
    process = subprocess.Popen(
        ["scummvm", f"--path={game.resolve()}", f"--savepath={output.resolve()}",
         f"--config={output.resolve() / 'scummvm.ini'}", "--music-driver=fluidsynth", f"--soundfont={font}",
         "tentacle"], stdout=log, stderr=subprocess.STDOUT,
        env={**os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(audio.resolve())})
    started = time.monotonic()
    trace, levels = [], []

    def frame():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited while observing room entries")
        image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
        observed = next((name for name, rgb in ROOM_COLORS.items()
                         if close_rgb(image.getpixel((208, 224)), rgb, 8)), None)
        color = image.getpixel(STOCK_SAMPLE)
        power = voice_power(audio)
        row = Sample(time.monotonic() - started, observed == "service" and close_rgb(color, ARRIVAL_COLOR, 12),
                     power >= MIN_ARRIVAL_POWER, observed == "service" and close_rgb(color, COMPLETED_COLOR, 12))
        if observed:
            trace.append((observed, row))
            levels.append(round(power, 2))
        return observed, row, image

    def until(label, condition, timeout=16):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            room, row, image = frame()
            if condition(room, row, image):
                image.save(output / f"{label}.png")
                return row
            time.sleep(.045)
        image.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native room-entry witness did not reach {label}: {room}, {row}")

    def preserve_completion(label, active_since):
        return until(label, lambda room, row, _: room == "service" and row.routine_finished
                     and not row.warning_audible and row.seconds >= active_since + DELAY + SETTLE)

    def approach_service(label, door, *, retry_control=False):
        _walk_click(*door)

        def active(room, row, _):
            return room == "service" and row.warning_lit and row.warning_audible

        if retry_control:
            # Like the reference replay, retry a missed opening input
            # only while the original room is still positively visible.
            sent = time.monotonic() - started
            result = until(label + "-first-input", lambda room, row, image:
                           active(room, row, image) or (room == "control" and row.seconds >= sent + 4))
            if result.warning_lit and result.warning_audible:
                return result
            _walk_click(*door)
        return until(label, active)

    try:
        until("control-before-entry", lambda room, row, _: room == "control" and not row.warning_audible)
        time.sleep(2)
        if look_only:
            # Looking is a separate native route. An in-progress description
            # must not suppress the first WalkTo in the positive replay.
            subprocess.run(["xdotool", "mousemove", "768", "400"], check=True, timeout=5)
            time.sleep(.2)
            subprocess.run(["xdotool", "click", "3"], check=True, timeout=5)
            marker = time.monotonic() - started
            until("look-alone-does-not-enter", lambda room, row, _: room == "control" and
                  not row.warning_audible and row.seconds >= marker + 7)
            assert all(room == "control" and not row.warning_audible for room, row in trace)
            return
        first = approach_service("arrival-from-control", (768, 400), retry_control=True)
        _walk_click(240, 400)
        until("control-during-aborted-cue", lambda room, row, _: room == "control"
              and row.seconds < first.seconds + DELAY)
        until("control-past-aborted-deadline", lambda room, row, _: room == "control"
              and not row.warning_audible and row.seconds >= first.seconds + DELAY + SETTLE)
        second = approach_service("control-reentry", (768, 400))
        preserve_completion("natural-completion", second.seconds)
        _push_terminal(*PANELS["alarm"][2])
        until("original-alarm", lambda room, _, image: room == "service"
              and close_rgb(image.getpixel(PANELS["alarm"][2]), PANELS["alarm"][0], 24))
        _push_terminal(*PANELS["status"][2])
        until("original-acknowledgement", lambda room, _, image: room == "service"
              and close_rgb(image.getpixel(PANELS["status"][2]), PANELS["status"][0], 24))
        _walk_click(800, 400)
        until("reactor-before-return", lambda room, row, _: room == "reactor" and not row.warning_audible)
        third = approach_service("arrival-from-reactor", (448, 400))
        preserve_completion("reactor-return-completion", third.seconds)
        verify_arrivals(trace, room="service", origins=("control", "control", "reactor"), delay=DELAY)
    finally:
        (output / "observations.json").write_text(json.dumps([
            {"room": room, "entry_tone": power, **asdict(sample)}
            for (room, sample), power in zip(trace, levels, strict=True)
        ], indent=2) + "\n")
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        log.close()


def run(browser, output):
    report = json.loads((browser / "browser-room-cue.json").read_text())
    project = browser / "station-arrival.studio.json"
    archive = browser / "station-arrival.zip"
    assert report["passed"] and sha256(project.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    arrival_route(game, output / "look-only", look_only=True)
    arrival_route(game, output / "entries")
    # Keep the new arrival tone out of the existing alarm baseline without
    # modifying the Studio ZIP or how the original game is played.
    ends = play_station(game, output / "both-endings", game / "project.json",
                        service_observer=lambda *_: time.sleep(DELAY + SETTLE))
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-room-entry.json").write_text(json.dumps({
        **report, "door_origins": ["control", "control", "reactor"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
