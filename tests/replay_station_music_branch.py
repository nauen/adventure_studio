"""Distinguish two conditional jumps from unchanged play in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click
from adventure_studio.scumm_station_probe import close_rgb, run as play_station
from replay_station_music_loop import RATE, capture, first_tone
from station_imuse_level_oracle import _band

INTRO = 220.
MODES = {"pull": ((399, 552), 523.251131), "push": ((410, 534), 783.990872),
         "close": ((232, 565), 329.627557)}
PITCHES = [spec[1] for spec in MODES.values()]


def record(game, folder, font, choice):
    folder.mkdir()
    raw = folder / "runtime.raw"
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={folder.resolve()}",
               f"--config={folder.resolve() / 'native.ini'}", "--music-driver=fluidsynth",
               f"--soundfont={font}", "--music-volume=255", f"--output-rate={RATE}", "tentacle"]

    with (folder / "scummvm.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(raw.resolve())})
        deadline = time.monotonic() + 40

        def wait(predicate, label):
            while time.monotonic() < deadline and proc.poll() is None:
                result = predicate()
                if result is not None and result is not False:
                    return result
                time.sleep(.045)
            raise RuntimeError(f"{folder.name}: no {label}, exit={proc.poll()}")

        def recorded():
            return raw.stat().st_size / (RATE * 4) if raw.exists() else 0

        def frame():
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"])

        try:
            wait(lambda: close_rgb(frame().getpixel((208, 224))[:3], (65, 88, 120), 8),
                 "Control room")
            time.sleep(.5)
            before = recorded()
            subprocess.run(["xdotool", "key", "o"], check=True, timeout=5)
            time.sleep(.2)
            _click(304, 400)
            start = wait(lambda: first_tone(capture(raw), INTRO, before) if recorded() >= before + .3 else None,
                         "audible opening after Open on Tool")
            wait(lambda: recorded() >= start + .65, "opening is already playing")
            _click(*choice)
            time.sleep(.2)
            _click(304, 400)
            click = recorded()
            assert .55 < click - start < 1.8, (click, start)
            frame().save(folder / "action-click.png")
            wait(lambda: recorded() >= start + 3.65, "audio past the embedded branch")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    return start, click, capture(raw)


def inspect_audio(start, click, audio, wanted):
    pre = _band(audio, start + .98, start + 1.65, INTRO)
    early = {str(p): _band(audio, start + 1.05, start + 1.7, p) for p in PITCHES}
    late = {str(p): _band(audio, start + 2.25, start + 3.18, p) for p in PITCHES}
    no_replay = _band(audio, start + 2.25, start + 3.18, INTRO)
    first = first_tone(audio, wanted, start + 1.6, start + 3.7)
    detail = dict(intro=pre, before_marker=early, after_marker=late, intro_after_marker=no_replay,
                  first_note=None if first is None else first - start, click=click - start)
    print(json.dumps(detail), flush=True)
    assert pre > 55 and max(early.values()) < .35 * pre, detail
    expected = late[str(wanted)]
    assert expected > 55 and max(val for key, val in late.items() if key != str(wanted)) < .42 * expected, detail
    assert no_replay < .40 * pre and first is not None and 1.78 < first - start < 2.42, detail
    return detail


def play(archive, output, report=None):
    if report:
        assert report["passed"] and report["reopen_width"] == 430
        assert report["archive_sha256"] == sha256(archive.read_bytes()).hexdigest()
        assert archive.read_bytes() == (archive.parent / "mobile.zip").read_bytes()
        assert report["saved_sha256"] == sha256((archive.parent / "station-branches.studio.json").read_bytes()).hexdigest()
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    if report:
        assert {k: sha256((game / k).read_bytes()).hexdigest() for k in report["linked_sha256"]} == report["linked_sha256"]
    font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))))
    details = {}
    for mode, (point, expected) in MODES.items():
        print(f"Opening fresh game: {mode}", flush=True)
        details[mode] = inspect_audio(*record(game, output / mode, font, point), expected)
    timing = [d["first_note"] for d in details.values()]
    assert max(timing) - min(timing) < .3, details
    if report:
        ends = play_station(game, output / "both-endings", game / "project.json")
        assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-music-branch.json").write_text(json.dumps({
        "passed": True, "browser_exact": bool(report), "audio_branches": details,
        "both_endings_passed": bool(report), "checkpoint_unchanged": bool(report),
    }, indent=2) + "\n")


def smoke(output, compiler):
    """Diagnostic only: compiles real editor data without claiming browser proof."""
    from examples.build_station import EXAMPLE, author_project
    from adventure_studio.studio_project import parse_studio_project
    from adventure_studio.studio_sequences import append_sequence_step, import_room_music
    from adventure_studio.studio_export import export_native_project
    from test_v6_music_branch_contract import KIND, MUSIC, ROUTE, puzzle_midi

    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), output / "sources"))
    midi = output / "hooks.mid"
    midi.write_bytes(puzzle_midi())
    raw = import_room_music(raw, ROUTE[0], MUSIC, str(midi), assign=False)
    raw = append_sequence_step(raw, *ROUTE[:2], "Open", "Musik starten", None, None, MUSIC, None)
    for trigger, value in (("Pull", 1), ("Push", 2), ("Close", 3)):
        raw = append_sequence_step(raw, *ROUTE[:2], trigger, KIND, None, None, MUSIC, value)
    archive = output / "smoke.zip"
    export_native_project(raw, compiler, archive, story_raw=story)
    play(archive, output)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2:
        smoke(folder, Path(sys.argv[2]))
    else:
        play(folder / "adventure.zip", folder, json.loads((folder / "browser-music-branch.json").read_text()))
