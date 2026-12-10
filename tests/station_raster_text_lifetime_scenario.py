"""Prepared witness that a temporary raster label does not imprint on the room."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from PIL import ImageChops

from adventure_studio.scumm_room_notice import RASTER_TEXT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_walk_targets import actor_walk_controls
from replay_station_cue_capture import VERBS

ROOM, PANEL, TECH = "Service", "StatusPanel", "SpeakerTechnician"
LABELS = ((74, 67, "BLEIBT"), (156, 67, "NUR JETZT"))
ORIGIN = (192, 184)


def input_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # Both start as the existing persistent raster action. The normal
    # Studio author changes only the second label to temporary.
    for x, y, label in LABELS:
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", RASTER_TEXT_KIND,
                                   None, None, None, None, x, y, subtitle=label)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Actor laufen lassen",
                               TECH, None, None, None, 254, 82)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Auf Actor warten",
                               TECH, None, None, None)
    return story, raw


def observe(output: Path, process):
    measure, _, await_positions = actor_walk_controls(output, process)
    boxes = tuple((ORIGIN[0] + 2*x, ORIGIN[1] + 2*y,
                   ORIGIN[0] + 2*(x+58), ORIGIN[1] + 2*(y+16)) for x, y, _ in LABELS)

    def act(verb):
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15",
                        "mousedown", "1", "sleep", ".15", "mouseup", "1", "sleep", ".23"]
        run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def difference(a, b):
        return sum(ImageChops.difference(a, b).convert("L").histogram()[35:])

    def strips(name):
        frame = measure()[0]
        frame.save(output / f"{name}.png")
        return tuple(frame.crop(box) for box in boxes)

    await_positions("original", tech=32, robot=288)
    before = strips("undrawn-label-areas")
    act("Open")
    until = monotonic() + 6
    while monotonic() < until:
        shown = strips("both-labels-visible")
        changes = tuple(difference(a, b) for a, b in zip(before, shown))
        if min(changes) >= 70:
            break
        sleep(.1)
    else:
        raise AssertionError(f"Both labels must first become visible: {changes}")

    act("Close")
    await_positions("actor-repainted-both-label-areas", tech=254, robot=288)
    after = strips("same-room-after-repaint")
    remaining = tuple(difference(a, b) for a, b in zip(before, after))
    assert remaining[0] >= changes[0] * .7 and remaining[1] < 20, (changes, remaining)
    return dict(before_repaint_ink=changes, after_repaint_ink=remaining,
                temporary_removed_and_persistent_kept=True)
