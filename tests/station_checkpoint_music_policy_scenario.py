"""Use real MIDI signatures to distinguish restoring and retaining live music."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from subprocess import run
from time import monotonic, sleep

from PIL import ImageGrab

from adventure_studio.scumm_music_stop_all import STOP_ALL_MUSIC_KIND
from adventure_studio.scumm_station_probe import PANELS, close_rgb
from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from replay_station_cue_capture import VERBS
from station_music_bus_stop_scenario import FREQUENCIES, PANEL, PLAYER_A, PLAYER_B, ROOM, seed
from station_named_music_pcm import measure_window, midi_track

# The tested game save stays separate from the reference checkpoint and menu slots.
SLOTS = (17, 18)
A_COLOR, B_COLOR = "#8ab243", "#be843b"
POINT = (400, 192)
ACTIONS = (("Sichern A", "1", 10), ("Laden A", "2", 73),
           ("Sichern B", "3", 136), ("Laden B", "4", 199))


def input_project():
    story, raw = seed()
    doc = parse_document(raw)
    # Replace only the authored two-track contrast actions from the reusable
    # fixture. Do not edit the existing Station reference interactions.
    contrast_tracks = (
        MusicAsset(PLAYER_A, midi_track(((65, 480),) * 48, 0)),
        MusicAsset(PLAYER_B, midi_track(((79, 480),) * 48, 1)),
    )
    # Restore may not retrigger a note that was already held across the save.
    # A recurrent note-on tests whether the restored sequencer actually runs.
    raw = canonical_json(replace(doc, interaction_sequences=tuple(
        seq for seq in doc.interaction_sequences
        if (seq.room, seq.hotspot_id, seq.verb) not in ((ROOM, PANEL, "Open"), (ROOM, PANEL, "Pull"))),
        music_assets=tuple(a for a in doc.music_assets if a.id not in (PLAYER_A, PLAYER_B)) + contrast_tracks))
    for verb, track, color in (("Open", PLAYER_A, A_COLOR), ("Close", PLAYER_B, B_COLOR)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, STOP_ALL_MUSIC_KIND, None, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Musik starten", None, None, track, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None, None, 9, subtitle=color)
    action_ids = []
    for label, key, x in ACTIONS:
        raw, identifier = save_custom_verb(raw, None, label, x, 192, ord(key))
        action_ids.append(identifier)
    # The normal Studio must provide the four actual save/load operations
    # with the author-selected music policy; no native script editing here.
    return story, raw, tuple(action_ids)


def observe(output: Path, process):
    pcm = output / "station-alarm.raw"
    saves = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
    files = tuple(saves / f"tentacle.c{slot:02d}" for slot in SLOTS)
    assert not any(path.exists() for path in files)

    def picture():
        assert process.poll() is None
        return ImageGrab.grab().convert("RGB")

    def click(verb=None, key=None):
        target = PANELS["status"][2]
        command = ["xdotool", "key", key, "sleep", ".25"] if key else ["xdotool"]
        for x, y in (target,) if key else (VERBS[verb], target):
            command += ["mousemove", str(x), str(y), "sleep", ".15",
                        "mousedown", "1", "sleep", ".15", "mouseup", "1", "sleep", ".23"]
        run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def tones():
        start = pcm.stat().st_size // 4 * 4
        sleep(.55)
        end = pcm.stat().st_size // 4 * 4
        raw = pcm.read_bytes()[start:end]
        duration = len(raw) / (44100 * 4)
        assert duration >= .25
        return measure_window(raw, 0, duration, frequencies=FREQUENCIES[:2])

    def visible(color):
        return close_rgb(picture().getpixel(POINT), tuple(bytes.fromhex(color[1:])), 8)

    def signal(label, channel, color):
        until = monotonic() + 10
        result = (0, 0)
        while monotonic() < until:
            result = tones()
            other = result[1 - channel]
            if result[channel] > max(160, 4 * other) and visible(color):
                picture().save(output / f"{label}.png")
                return result
        picture().save(output / f"{label}-missing.png")
        raise AssertionError(f"{label}: expected channel {channel}, readings {result}")

    evidence = {}
    for case, (save_key, load_key, restore, path) in enumerate((
        ("1", "2", True, files[0]), ("3", "4", False, files[1]),
    )):
        click("Open")
        evidence[f"{case}-saved-tone"] = signal(f"{case}-playing-a", 0, A_COLOR)
        click(key=save_key)
        until = monotonic() + 10
        while monotonic() < until and not (path.exists() and path.stat().st_size > 32):
            sleep(.12)
        assert path.exists() and path.stat().st_size > 32, path
        sleep(.3)
        digest = sha256(path.read_bytes()).hexdigest()
        click("Close")
        evidence[f"{case}-alternate-tone"] = signal(f"{case}-playing-b", 1, B_COLOR)
        click(key=load_key)
        # World state is the same after both loads; only the sounded music
        # differs, so a failed load cannot count as “keep the live music”.
        evidence[f"{case}-after-load"] = signal(f"{case}-restored-world", 0 if restore else 1, A_COLOR)
        assert sha256(path.read_bytes()).hexdigest() == digest
        evidence[f"{case}-checkpoint-sha256"] = digest
    return evidence
