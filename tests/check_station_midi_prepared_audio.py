"""Measure edited MIDI from the stock Station run's captured stereo PCM."""
from array import array
from math import cos, pi
import sys

from studio_midi_track_fixture import CAPTURE_HZ


def _energy(samples, rate, frequency):
    coefficient = 2 * cos(2 * pi * frequency / rate)
    previous = current = 0.0
    for sample in samples:
        previous, current = current, sample + coefficient * current - previous
    return current * current + previous * previous - coefficient * current * previous


def read_stereo_s16le(raw: bytes, rate: int):
    """Parse the SDL disk capture used by the stock Station run."""
    if type(rate) is not int or rate < 4000 or len(raw) % 4:
        raise ValueError("Expected complete stereo signed-16 PCM frames.")
    wave = array("h")
    wave.frombytes(raw)
    if sys.byteorder == "big":
        wave.byteswap()
    # Measure each channel independently; do not cancel out stereo phase.
    return wave[::2], wave[1::2]


def observed_midi_markers(raw: bytes, rate: int = 44100):
    """Return one timestamp per strong distinct channel-independent tone."""
    channels = read_stereo_s16le(raw, rate)
    width = rate // 4
    first = {}
    for offset in range(0, len(channels[0]) - width + 1, width // 2):
        for channel in channels:
            block = channel[offset:offset+width]
            mean = sum(block) / width
            centered = [value - mean for value in block]
            square = sum(value * value for value in centered)
            if square < width * 128**2:
                continue
            ratios = {name: max(_energy(centered, rate, frequency + delta)
                                for delta in (-5, -2.5, 0, 2.5, 5))
                      / (square * width / 2)
                      for name, frequency in CAPTURE_HZ.items()}
            for name, strength in ratios.items():
                if strength >= 0.18 and strength >= max(v for k, v in ratios.items() if k != name) * 2.5:
                    first.setdefault(name, round(offset / rate, 4))
    return first


def verify_edited_midi_markers(raw: bytes, rate: int = 44100):
    heard = observed_midi_markers(raw, rate)
    if set(heard) != {"first", "second"}:
        raise AssertionError(f"Expected first and second music cues only: {heard}")
    if not 0.45 <= heard["second"] - heard["first"] <= 1.05:
        raise AssertionError(f"The edited MIDI did not preserve the time between cues: {heard}")
    return heard
