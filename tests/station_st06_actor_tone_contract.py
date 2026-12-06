"""ST06 additional author edits: use one stored sequence, not a second track graph."""
from dataclasses import replace
from math import sqrt
from statistics import median

from adventure_studio.scumm_project import DelayStep, PanCameraStep, SoundEffectStep, WalkActorStep
from check_station_midi_prepared_audio import _energy
from station_st06_timeline_oracle import TARGET


def expected_extra_steps(sequence, tone_id):
    """Cue values change; wait dependencies and the stable ending remain."""
    assert (sequence.room, sequence.hotspot_id, sequence.verb) == TARGET and sequence.skippable
    steps = list(sequence.steps)
    replacements = (
        (PanCameraStep(480), PanCameraStep(472)),
        (DelayStep(6), DelayStep(9)),
        (WalkActorStep("SpeakerPilot", 504, 132), WalkActorStep("SpeakerPilot", 500, 132)),
        (SoundEffectStep("EvacuationSignal", "start"), SoundEffectStep(tone_id, "start")),
        (SoundEffectStep("EvacuationSignal", "stop"), SoundEffectStep(tone_id, "stop")),
    )
    for before, after in replacements:
        if steps.count(before) != 1:
            raise AssertionError(f"Original cue must occur exactly once: {before}")
        steps[steps.index(before)] = after
    return replace(sequence, steps=tuple(steps))


def prove_actor_shift(control, candidate, *, control_x=480, candidate_x=472):
    """Measure changed arrival pose while keeping the downstream ending untouched."""
    def measured(trace, camera):
        samples = [f["evacuation"]["pilot_x"] for f in trace
                   if (f["evacuation"]["camera"] == camera
                       and f["evacuation"]["pilot_x"] is not None
                       and f["evacuation"]["signal_pixels"] >= 120)]
        if len(samples) < 3 or max(samples) - min(samples) > 2:
            raise AssertionError(f"Expected a stable, held figure at camera X{camera}: {samples}")
        return median(samples)

    before, after = measured(control, control_x), measured(candidate, candidate_x)
    if not 3 <= before - after <= 5:
        raise AssertionError(f"Expected visible 4px movement between held shots: {before}, {after}")
    return before, after


def prove_replaced_tone(control_channels, candidate_channels, rate, before_hz=880, after_hz=1250):
    """Measure the radio phase before music starts, even if stereo channels differ."""
    def score(channels, hz):
        values = []
        width = rate // 8
        for channel in channels:
            for i in range(0, len(channel) - width + 1, width):
                block = channel[i:i + width]
                values.append(2 * sqrt(max(0, _energy(block, rate, hz))) / width)
        if not values:
            raise AssertionError("Expected complete intervals of pre-music audio")
        return max(values)

    before = score(control_channels, before_hz)
    after = score(candidate_channels, after_hz)
    old_remaining = score(candidate_channels, before_hz)
    if min(before, after) < 60 or after < old_remaining * 3:
        raise AssertionError(f"Replacement tone not observed: before={before:.0f}, after={after:.0f}, old={old_remaining:.0f}")
    return before, after, old_remaining


def compare_full_projects(before_path, after_path, reopened_path, tone_id, voc):
    from adventure_studio.scumm_project import SoundAsset, parse_document
    from adventure_studio.studio_project import parse_studio_project

    base_story, base_raw = parse_studio_project(before_path.read_text())
    edited_story, edited_raw = parse_studio_project(after_path.read_text())
    reopened_story, reopened_raw = parse_studio_project(reopened_path.read_text())
    if base_story != edited_story or edited_story != reopened_story:
        raise AssertionError("Original Station story changed")
    base, edited, reopened = map(parse_document, (base_raw, edited_raw, reopened_raw))
    expected = replace(base, sound_assets=(*base.sound_assets, SoundAsset(tone_id, "Airlock", voc)),
                       interaction_sequences=tuple(expected_extra_steps(seq, tone_id)
                                                   if (seq.room, seq.hotspot_id, seq.verb) == TARGET else seq
                                                   for seq in base.interaction_sequences))
    assert edited == reopened == expected, "The reopened project changed outside the selected five cue values and one sound asset"
