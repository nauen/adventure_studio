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


def verify_signal(samples, *, planned_seconds, stopped_at=None, stop_requested_at=None, settle=0.45):
    """Prove that a distinct stop prevents the routine's late observable effect.

    Times are relative to visible activation. For a pushed status panel,
    stop uses the independent visible acknowledgement, not the mouse click
    before the actor walks over. The observer retains frames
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
    if stop_requested_at is not None and (
        not isfinite(stop_requested_at) or stopped_at is None
        or not 0 < stop_requested_at <= stopped_at <= stop_requested_at + .9
    ):
        raise ValueError("The status panel did not acknowledge Stop promptly")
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


def verify_room_departure(room_samples, *, service, next_room, planned_seconds, settle=.45):
    """Distinguish a real room departure/re-entry from merely hiding the light.

    Room identities must come from the rendered scene, not requested clicks.
    The observer retains both visual samples and PCM past the original
    deadline; outside the Service room only audio is observable continuously.
    """
    pairs = tuple(room_samples)
    if not pairs or service == next_room:
        raise ValueError("Distinct Service and destination room identities are required")
    if pairs[0][0] != service:
        raise ValueError("No Service baseline")
    left_at = next((sample.seconds for room, sample in pairs if room == next_room), None)
    if left_at is None or not 0 < left_at < planned_seconds - settle:
        raise ValueError("The destination was not reached during the running signal")
    if not any(room == service and sample.warning_lit and sample.warning_audible
               for room, sample in pairs if 0 < sample.seconds < left_at):
        raise ValueError("No active signal in Service before leaving")
    if not any(room == service and sample.seconds > left_at + settle
               for room, sample in pairs):
        raise ValueError("No visible return to Service after departure")
    if pairs[-1][0] != service:
        raise ValueError("The late observation must still be in the restored Service room")
    verify_signal((sample for _, sample in pairs), planned_seconds=planned_seconds,
                  stopped_at=left_at, settle=settle)
