"""Focused native witness for automatic room cues; samples come from images/PCM."""
from math import isfinite

from station_parallel_signal_oracle import verify_signal


def verify_arrivals(trace, *, room, origins, delay, settle=.45):
    """Prove the arrival trigger from each visible origin, then native stop.

    Each source room must be visibly reached. Audio can still be measured
    outside the room; light and completion must be sampled in the room.
    """
    trace = tuple(trace)
    if not trace or not origins or room in origins:
        raise ValueError("Missing or invalid room-entry observations")
    if any(not isfinite(s.seconds) for _, s in trace) or any(
        current.seconds <= previous.seconds
        for (_, previous), (_, current) in zip(trace, trace[1:])
    ):
        raise ValueError("Room-entry observations must be chronological")
    entries = [i for i in range(1, len(trace)) if trace[i][0] == room and trace[i-1][0] != room]
    if [trace[i-1][0] for i in entries] != list(origins):
        raise ValueError("Did not observe the expected door arrivals")
    for number, begin in enumerate(entries):
        limit = entries[number+1] if number+1 < len(entries) else len(trace)
        end = next((i for i in range(begin+1, limit) if trace[i][0] != room), limit)
        observations = [sample for _, sample in trace[begin:end]]
        before = trace[begin-1][1]
        onset = next((s for s in observations if s.warning_lit and s.warning_audible), None)
        if before.warning_audible or onset is None or onset.seconds - observations[0].seconds > settle:
            raise ValueError("Signal was not observed directly after entering")
        # The renderer can show the light before the disk audio window
        # includes the new tone. Start the clock at the first real effect;
        # we still require both modalities together within the settle window.
        start = next(s.seconds for s in observations if s.warning_lit or s.warning_audible)
        if end < limit and trace[end][1].seconds - start < delay:
            # PCM remains observable outside; the eventual clean re-entry
            # is a separate visit and not evidence for the cancelled one.
            departed = trace[end][1].seconds
            after = [sample for _, sample in trace[end:limit]]
            if any(s.routine_finished for s in observations + after) or any(
                s.warning_audible for s in after if s.seconds >= departed + settle
            ):
                raise ValueError("The previous visit's cue continued after leaving")
            if after[-1].seconds < start + delay + settle:
                raise ValueError("No observation beyond the cancelled cue's deadline")
        else:
            from dataclasses import replace
            verify_signal(
                (replace(sample, seconds=sample.seconds - start) for sample in (before, *observations)),
                planned_seconds=delay, settle=settle)
