"""Prepared native witness for approach width, not sprite or scale changes."""
from dataclasses import replace
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from PIL import ImageChops

from adventure_studio.scumm_project import InteractionSequence, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.scumm_walk_target import WALK_TO_ACTOR_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_walk_targets import actor_walk_controls
from replay_station_cue_capture import VERBS

ROOM, TECH, ROBOT, PANEL = "Service", "SpeakerTechnician", "SpeakerRobot", "StatusPanel"
QUERY = "ApproachWidth"
TARGET_X = 288
NATIVE_WIDTH, AUTHORED_WIDTH = 24, 48
FIXED_DISTANCE = 24


def input_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    # Open and Close use the exact same ordinary walk with distance 0. The
    # Studio author will insert the width edit only on Close. Open on the
    # alarm panel uses an explicit distance and is an independent control.
    for hotspot, verb, distance in ((PANEL, "Open", 0), (PANEL, "Close", 0),
                                   ("AlarmPanel", "Open", FIXED_DISTANCE)):
        raw = append_sequence_step(raw, ROOM, hotspot, verb, "Actor versetzen", TECH, None, None, None, 32, 82)
        raw = append_sequence_step(raw, ROOM, hotspot, verb, WALK_TO_ACTOR_KIND, TECH, None, ROBOT, distance)
        raw = append_sequence_step(raw, ROOM, hotspot, verb, "Auf Actor warten", TECH, None, None, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen", None, None, "var:" + QUERY, 999)
    # The author will replace the reset value assignment by the real read;
    # if they leave the seed unchanged neither observable notice is valid.
    doc = parse_document(raw)
    notices = tuple(InteractionSequence(
        ROOM, PANEL, "LookAt", (RoomNoticeStep(f"ABSTANDSBREITE {value}", 115, 55),),
        condition_variable=QUERY, condition_state=value,
    ) for value in (NATIVE_WIDTH, AUTHORED_WIDTH))
    return story, canonical_json(replace(doc, interaction_sequences=(*doc.interaction_sequences, *notices)))


def observe(output: Path, process):
    measure, _, await_positions = actor_walk_controls(output, process)
    box = (416, 274, 810, 346)

    def act(verb, panel="status"):
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS[panel][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15",
                        "mousedown", "1", "sleep", ".15", "mouseup", "1", "sleep", ".23"]
        run([*command, "mousemove", "813", "232"], check=True, timeout=5)

    def text_after_read(label):
        before = measure()[0].crop(box)
        act("Pull")
        act("LookAt")
        until = monotonic() + 8
        while monotonic() < until:
            current = measure()[0].crop(box)
            delta = ImageChops.difference(current, before).convert("L")
            if sum(delta.histogram()[35:]) >= 100:
                current.save(output / f"{label}.png")
                return current
            sleep(.05)
        measure()[0].save(output / f"{label}-missing.png")
        raise AssertionError(f"No visible width value for {label}")

    await_positions("original", tech=32, robot=TARGET_X)
    act("Open")
    old_gap = NATIVE_WIDTH + NATIVE_WIDTH // 2
    normal = await_positions("normal-default-gap", tech=TARGET_X - old_gap, robot=TARGET_X)
    old_label = text_after_read("read-normal-width")
    sleep(3)
    act("Close")
    new_gap = AUTHORED_WIDTH + AUTHORED_WIDTH // 2
    widened = await_positions("widened-default-gap", tech=TARGET_X - new_gap, robot=TARGET_X)
    new_label = text_after_read("read-authored-width")
    assert ImageChops.difference(old_label, new_label).getbbox() is not None
    sleep(3)
    act("Open", "alarm")
    explicit = await_positions("explicit-distance-unchanged", tech=TARGET_X - FIXED_DISTANCE, robot=TARGET_X)
    return dict(default_approach=normal, widened_approach=widened, fixed_distance_control=explicit)
