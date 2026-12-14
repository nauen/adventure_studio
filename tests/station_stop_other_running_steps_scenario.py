"""Use the existing two-cue Station fixture to distinguish all-stop from one stopped cue."""
import os
from pathlib import Path
from subprocess import run
from time import monotonic, sleep

from PIL import ImageGrab

from adventure_studio.scumm_station_probe import PANELS, close_rgb
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from replay_station_cue_capture import VERBS
from station_wait_room_cue_fixture import (
    CONTINUED, PANEL, RELAY_FINISHED, RELAY_SECONDS, ROOM, WARNING_FINISHED, WARNING_SECONDS, input_project,
)

POINT = (400, 192)
GAP = RELAY_SECONDS - WARNING_SECONDS


def seeded_project(path: Path):
    story, raw = parse_studio_project(input_project())
    # This is the ordinary next step of the interaction, not the action under
    # test. The browser author inserts the proposed cancellation above it.
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=CONTINUED)
    path.write_text(canonical_studio_project(story, raw))


def observe(output: Path, process):
    def screen():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def color(value):
        return tuple(bytes.fromhex(value.removeprefix("#")))

    def act(verb):
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".12",
                        "mousedown", "1", "sleep", ".15", "mouseup", "1", "sleep", ".22"]
        run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def positive(label, value, timeout):
        until = monotonic() + timeout
        while monotonic() < until:
            frame = screen()
            if close_rgb(frame.getpixel(POINT), color(value), 8):
                frame.save(output / f"{label}.png")
                return
            sleep(.06)
        screen().save(output / f"{label}-missing.png")
        raise AssertionError(f"Expected {label}: {value}")

    # New game: demonstrate both cues actually finish without cancellation.
    act("Open")
    positive("control-warning-finished", WARNING_FINISHED, WARNING_SECONDS + 4)
    positive("control-relay-finished", RELAY_FINISHED, GAP + 4)

    act("Open")
    act("Pull")
    positive("current-action-continues", CONTINUED, 2)
    until = monotonic() + RELAY_SECONDS + 2
    while monotonic() < until:
        frame = screen()
        pixel = frame.getpixel(POINT)
        if not close_rgb(pixel, color(CONTINUED), 8):
            frame.save(output / "cancelled-script-ran.png")
            raise AssertionError(f"An alternate cue changed the continuation color: {pixel}")
        sleep(.06)

    # A sweeping cancellation must not permanently stop the input handler or
    # make a named cue impossible to start later.
    act("Open")
    positive("restart-warning-finished", WARNING_FINISHED, WARNING_SECONDS + 4)
    positive("restart-relay-finished", RELAY_FINISHED, GAP + 4)
    return {"both_cues_completed_in_control": True, "current_action_continued": True,
            "neither_other_cue_survived": True, "both_cues_restarted": True}
