"""One independently identifiable, authorable Station 7 sound for ST06."""
from pathlib import Path

from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import import_room_sound
from check_station_midi_prepared_audio import read_stereo_s16le
from examples.build_station import EXAMPLE, author_project
from station_imuse_level_oracle import _tone

SIGNAL = "EvacuationAlternate"
OLD_PITCH, NEW_PITCH = 880, 1130
RATE = 44100


def author_timeline_fixture(work):
    """Offer two project sounds; the browser—not the fixture—chooses one."""
    root = Path(work)
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), root))
    acoustic = root / f"{SIGNAL}.voc"
    acoustic.write_bytes(original_voc_effect(NEW_PITCH, 5000))
    return canonical_studio_project(story, import_room_sound(raw, "Airlock", SIGNAL, str(acoustic)))


def observe_edited_sound(pcm, frames, gesture_seconds):
    # The click can precede the native scene by the actor's approach.
    # Measure before the independently observed gesture that starts MIDI,
    # including the true cue onset rather than a fixed post-click interval.
    start = frames[0]["pcm_offset"]
    end = next(frame["pcm_offset"] for frame in reversed(frames)
               if frame["seconds"] <= gesture_seconds - .1)
    chunk = RATE // 10 * 4
    if start % 4 or end % 4 or not 0 <= start < end <= len(pcm) or end - start < 3 * chunk:
        raise AssertionError("Missing complete pre-MIDI native PCM")
    scores = {OLD_PITCH: [], NEW_PITCH: []}
    for offset in range(start, end - chunk + 1, chunk):
        stereo = read_stereo_s16le(pcm[offset:offset + chunk], RATE)
        for expected in scores:
            scores[expected].append(max(_tone(channel, RATE, expected + shift)
                                        for channel in stereo for shift in (0, 9, 18)))
    witnesses = sum(new >= 250 and new > old * 5
                    for old, new in zip(scores[OLD_PITCH], scores[NEW_PITCH], strict=True))
    if witnesses < 3:
        raise AssertionError(f"Native scene did not play the selected alternate tone: {scores}")
    return {"selected_nominal_hz": NEW_PITCH, "original_nominal_hz": OLD_PITCH,
            "matching_100ms_windows": witnesses,
            "peak_selected": round(max(scores[NEW_PITCH]), 1),
            "peak_original": round(max(scores[OLD_PITCH]), 1)}
