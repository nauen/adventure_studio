"""Generate and measure two distinct MIDI layers for the named-track acceptance."""
from struct import pack

from adventure_studio.studio_midi_tracks import _write_vlq
from check_station_midi_prepared_audio import _energy, read_stereo_s16le

# Non-octave-spaced notes avoid accidentally identifying a harmonic of the
# theme as the second asset. The theme changes its note once without a restart.
THEME = ((62, 3840), (65, 7680))
LAYER = ((79, 11520),)
FREQUENCIES = tuple(440 * 2 ** ((note - 69) / 12) for note in (62, 65, 79))


def midi_track(notes, channel):
    events = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20")
    events.extend(bytes((0, 0xC0 + channel, 80)))
    for note, duration in notes:
        events.extend(bytes((0, 0x90 + channel, note, 100)))
        events.extend(_write_vlq(duration))
        events.extend(bytes((0x80 + channel, note, 0)))
    events.extend(b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(events)) + events


def measure_window(raw, start, end, rate=44100, frequencies=FREQUENCIES):
    channels = read_stereo_s16le(raw, rate)
    i, j = round(start * rate), round(end * rate)
    if i < 0 or j > len(channels[0]) or j - i < rate // 8:
        raise ValueError("Expected complete PCM window of at least one eighth second")
    signals = [block[i:j] for block in channels]
    return tuple(
        max((2 * max(_energy(block, rate, f + df) for df in (-4, -2, 0, 2, 4)) ** .5) / len(block)
            for block in signals) for f in frequencies
    )


def verify_named_mix(raw, windows, rate=44100):
    """Distinguish two active songs, independent gain/stop and continued theme.

    Windows are observation bounds from explicit timed game actions. Use the
    theme's exactly known note change as a post-stop control against a restart.
    """
    before, layers, quieter, stopped, next_note = [
        measure_window(raw, *windows[key], rate) for key in ("before", "layers", "quieter", "stopped", "next_note")
    ]
    assert before[0] > 100 and layers[0] > 100 and quieter[0] > 100 and stopped[0] > 100
    assert next_note[1] > 100 and next_note[0] < next_note[1] * .18, next_note
    assert layers[2] > 100 and layers[2] > before[2] * 5, (before, layers)
    # The editor's 40% is an iMUSE player level, not a linear PCM
    # amplitude promise. MIDI synth gain can follow a squared response
    # (0.4² ≈ 0.16). Require a large but clearly non-silent reduction.
    assert 0.10 < quieter[2] / layers[2] < .65, (layers, quieter)
    assert stopped[2] < layers[2] * .12 and next_note[2] < layers[2] * .12, (layers, stopped, next_note)
    for block in (quieter, stopped):
        assert .65 < block[0] / layers[0] < 1.45, (layers, block)
    return dict(zip(("before", "layers", "quieter", "stopped", "next_note"),
                    (before, layers, quieter, stopped, next_note), strict=True))
