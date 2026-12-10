"""Normal author fixture for hearing an iMUSE master adjustment independently of VOC."""
from subprocess import run
import time

from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_sequences import append_sequence_step
from replay_station_cue_capture import VERBS
from station_music_bus_stop_scenario import FREQUENCIES, PANEL, ROOM, seed
from station_named_music_pcm import measure_window

# The existing fixture contains two concurrent MIDI tones and a separate
# sustained VOC. This path doesn't stop a player or replace any asset.
REPLACEMENTS = ("Open", "Close", "LookAt")
RATE = 44100


def source():
    story, raw = seed()
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen", None, None, "var:MasterBefore", 127)
    for verb in REPLACEMENTS[1:]:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
    return story, raw


def observe(output, process):
    pcm = output / "station-alarm.raw"
    size = lambda: pcm.stat().st_size if pcm.exists() else 0
    effect_frequency = FREQUENCIES[-1]

    def click(verb):
        x, y = PANELS["status"][2]
        point = (310, 534) if verb == "LookAt" else VERBS[verb]
        run(["xdotool", "mousemove", *map(str, point), "sleep", ".15",
             "mousedown", "1", "sleep", ".15", "mouseup", "1",
             "sleep", ".23", "mousemove", str(x), str(y), "sleep", ".15",
             "mousedown", "1", "sleep", ".15", "mouseup", "1",
             "mousemove", "813", "232"], check=True, timeout=5)

    def capture():
        start = size() // 4 * 4
        time.sleep(.6)
        assert process.poll() is None
        raw = pcm.read_bytes()[start:size() // 4 * 4]
        duration = len(raw) / (RATE * 4)
        assert duration >= .25
        original = measure_window(raw, 0, duration, frequencies=FREQUENCIES)
        effect = measure_window(raw, 0, duration, frequencies=(effect_frequency * 11111 / 11025,))[0]
        return (*original[:2], max(original[2], effect))

    baseline = capture()
    for _ in range(3):
        click("Open")
        time.sleep(.45)
        before = capture()
        if all(signal > max(130, 4 * floor) for signal, floor in zip(before, baseline)):
            break
    else:
        raise AssertionError(("Never observed two MIDI tracks plus the VOC", before, baseline))
    click("Close")
    time.sleep(.35)
    muted = capture()
    click("LookAt")
    time.sleep(.35)
    restored = capture()
    for i in (0, 1):
        assert muted[i] < max(baseline[i] + 25, .20 * before[i]), (i, muted, before)
        assert restored[i] > .45 * before[i], (i, restored, before)
    assert muted[2] > .40 * before[2], (muted, before)
    return {"silence_floor": baseline, "before": before, "music_master_zero": muted, "restored_master": restored}
