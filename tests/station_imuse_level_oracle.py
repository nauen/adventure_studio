"""Measure runtime music ducking without mistaking silence or a restart for success."""
from dataclasses import dataclass
from math import sqrt
from statistics import median
import struct
import wave


from check_station_midi_prepared_audio import _energy, read_stereo_s16le

@dataclass(frozen=True)
class LevelWindows:
    # Times relative to the first real note, not to startup or input latency.
    baseline: tuple[float, float]
    ducked: tuple[float, float]
    recovered: tuple[float, float]
    marker: tuple[float, float] = (16.25, 17.75)


def read_wav(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2 or wav.getnchannels() not in (1, 2):
            raise ValueError("Expected 16-bit mono or stereo WAV from the native capture")
        rate = wav.getframerate()
        channels = wav.getnchannels()
        samples = struct.unpack(f"<{wav.getnframes() * channels}h", wav.readframes(wav.getnframes()))
    # Summing channels could cancel music in opposite stereo phase.
    return rate, tuple(samples[channel::channels] for channel in range(channels))


def read_sdl_capture(path, *, rate):
    """Use the explicitly configured capture rate; raw PCM has no header."""
    return rate, read_stereo_s16le(path.read_bytes(), rate)


def _tone(samples, rate, pitch):
    return 2 * sqrt(max(0.0, _energy(samples, rate, pitch))) / len(samples)


def _band(capture, start, end, pitch):
    rate, channels = capture
    # Short windows span multiple cycles and the median resists synth gate
    # boundaries, voice spikes, and transient responses to native commands.
    length = max(1, round(0.1 * rate))
    left, right = round(start * rate), round(end * rate)
    if left < 0 or right > len(channels[0]) or right - left < 5 * length:
        raise ValueError("Incomplete music measurement window")
    return median(max(_tone(channel[i:i + length], rate, pitch) for channel in channels)
                  for i in range(left, right - length + 1, length))


def prove_continuous_marker(control, candidate, *, control_start, candidate_start, windows):
    # The stock organ preset is not a sine generator: even the opening note
    # has strong octave harmonics, and the marker has a suboctave. Compare
    # both bands to the actually recorded untouched score at the same time.
    opening_pitch, marker_pitch = 261.625565, 523.251131

    def spectrum(recording, start, interval):
        lo, hi = interval
        low = _band(recording, start + lo, start + hi, opening_pitch)
        high = _band(recording, start + lo, start + hi, marker_pitch)
        if low + high < 10:
            raise AssertionError("Later score marker did not arrive without a restart or pause")
        return low / (low + high), high

    opening_shape, _ = spectrum(control, control_start, windows.baseline)
    control_shape, control_level = spectrum(control, control_start, windows.marker)
    actual_shape, actual_level = spectrum(candidate, candidate_start, windows.marker)
    separation = abs(control_shape - opening_shape)
    if separation < .14 or control_level < 10:
        raise AssertionError("Untouched score does not supply a distinct later marker")
    if abs(actual_shape - control_shape) > .3 * separation or not .75 <= actual_level / control_level <= 1.25:
        raise AssertionError("Later score marker did not arrive without a restart or pause: "
                             f"opening {opening_shape:.3f}, expected {control_shape:.3f}, "
                             f"actual {actual_shape:.3f}")


def prove_level_change(control, candidate, *, control_start, candidate_start, windows, native_level):
    """Compare equal authored score positions in two uncut native captures.

    Sync to the audible first note once. Do not separately align the later
    marker: a replay or pause would otherwise be made to look correct.
    """
    pitches = (261.625565, 523.251131)
    levels = {}
    for key in ("baseline", "ducked", "recovered", "marker"):
        start, end = getattr(windows, key)
        pitch = pitches[key == "marker"]
        ref = _band(control, start + control_start, end + control_start, pitch)
        current = _band(candidate, start + candidate_start, end + candidate_start, pitch)
        if ref < 10:
            raise AssertionError(f"Control has no measurable music in {key}: {ref:.1f}")
        levels[key] = current / ref

    if not 0.75 <= levels["baseline"] <= 1.25:
        raise AssertionError(f"Candidate does not start at the control level: {levels}")
    # This capture uses FluidSynth, not linear PCM gain. ScummVM's iMUSE
    # Player::setVolume applies (vol+1)/128, and FluidSynth's SF2.01 CC7
    # attenuation (default_att_mod + gen_conv.c) squares the level in amplitude.
    # Quantization, reverb tail and note phase allow a small relative band.
    expected_amplitude = ((native_level + 1) / 128) ** 2
    if not 0.75 * expected_amplitude <= levels["ducked"] <= 1.25 * expected_amplitude:
        raise AssertionError(f"Music must be quieter but stay audible at the authored level: "
                             f"expected amplitude {expected_amplitude:.3f}, got {levels}")
    recovery_begin, recovery_end = windows.recovered
    middle = (recovery_begin + recovery_end) / 2
    for lo, hi in ((recovery_begin, middle), (middle, recovery_end)):
        reference = _band(control, lo + control_start, hi + control_start, pitches[0])
        value = _band(candidate, lo + candidate_start, hi + candidate_start, pitches[0])
        if reference < 10 or not 0.75 * reference <= value <= 1.25 * reference:
            raise AssertionError(f"Music level did not recover and stay stable at {lo:g}–{hi:g}s: {levels}")

    prove_continuous_marker(control, candidate, control_start=control_start,
                            candidate_start=candidate_start, windows=windows)
    return levels
