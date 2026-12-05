"""Acceptance oracles for the distinct native start/abort paths of Station S02.

The observer must read actual X11 images and captured PCM from one run. These
checks do not infer playback from generated opcodes or authored timeline data.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Sample:
    seconds: float
    warning_lit: bool
    warning_audible: bool
    routine_finished: bool


def verify_signal(samples, *, planned_seconds, stopped_at=None, settle=0.45):
    """Prove that a distinct stop prevents the routine's late observable effect.

    Times are relative to the actual Start click. The observer retains frames
    through (not just until) the time at which the cancelled routine would
    finish. `routine_finished` is a different visible marker from warning_lit;
    that marker exists only on the unbroken natural route.
    """
    samples = tuple(samples)
    if not samples or not isfinite(planned_seconds) or planned_seconds <= 0 or settle <= 0:
        raise ValueError("Missing or invalid native signal observations")
    if any(not isfinite(s.seconds) for s in samples) or any(
        current.seconds <= previous.seconds for previous, current in zip(samples, samples[1:])
    ):
        raise ValueError("Native signal samples must be chronological")
    if samples[0].seconds >= 0 or any(
        (s.warning_lit or s.warning_audible or s.routine_finished) for s in samples if s.seconds < 0
    ):
        raise ValueError("No clean before-start baseline")
    off_deadline = planned_seconds if stopped_at is None else stopped_at
    if not isfinite(off_deadline) or not 0 < off_deadline <= planned_seconds:
        raise ValueError("Stop was not observed within the planned warning window")
    if not any(s.warning_lit and s.warning_audible and not s.routine_finished
               for s in samples if 0 <= s.seconds < off_deadline):
        raise ValueError("Warning light and audio were never observed running together")
    if samples[-1].seconds < planned_seconds + settle:
        raise ValueError("Missing observation beyond the original deadline")
    if any(s.warning_lit or s.warning_audible for s in samples if s.seconds >= off_deadline + settle):
        raise ValueError("Warning light or audio persisted past the allowed stop")
    if stopped_at is None:
        if any(s.routine_finished for s in samples if s.seconds < planned_seconds - settle):
            raise ValueError("Natural completion happened before the planned wait")
        if not any(s.routine_finished for s in samples if s.seconds >= planned_seconds):
            raise ValueError("Natural completion never reached its visible marker")
    elif any(s.routine_finished for s in samples):
        raise ValueError("A cancelled routine still ran its delayed completion")
