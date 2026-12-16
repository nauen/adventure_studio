"""Normal Station author setup for queued turns; proof code only, no source patch."""
import time
from pathlib import Path
import re

from adventure_studio.scumm_native_predicates import ACTOR_FACING
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_queued_actor_turn import (
    HOLD_FIGURE_FACING_KIND, QueuedActorTurnStep, ActorTurnPolicyStep,
    RELEASE_FIGURE_FACING_KIND, TURN_FIGURE_KIND,
)
from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND
from adventure_studio.scumm_station_probe import PANELS
from adventure_studio.studio_sequences import (
    _identity, append_sequence_step, append_selected_sequence_step, duplicate_sequence_variant,
)
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import PANEL, ROOM, seed

FIGURE = "SpeakerTechnician"
CASES = (
    ("Open", "W", None, "AS_TURN_WEST"),
    ("Pull", "E", HOLD_FIGURE_FACING_KIND, "AS_TURN_LOCKED"),
    ("Close", "E", RELEASE_FIGURE_FACING_KIND, "AS_TURN_EAST"),
)
CARD = 2


def source():
    story, raw = seed()
    for i, (verb, direction, mode, marker) in enumerate(CASES, 1):
        if mode is None:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Actor drehen",
                                       FIGURE, None, None, None, direction="E")
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Auf Actor warten",
                                       FIGURE, None, None, None)
        else:
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Auf Actor warten",
                                   FIGURE, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:TurnPhase", i)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", DEBUG_CHECKPOINT_KIND,
                               None, None, None, None, subtitle="AS_TURN_BASELINE")
    base = f"{ROOM}|{PANEL}|LookAt"
    for i, (_, _, _, marker) in enumerate(CASES, 1):
        facing = "W" if i <= 2 else "E"
        prior = parse_document(raw).interaction_sequences
        draft = duplicate_sequence_variant(raw, base, f"native:{ACTOR_FACING}:{FIGURE}:{facing}", 0,
                                           second_target="var:TurnPhase", second_value=i)
        variant = next(item for item in parse_document(draft).interaction_sequences if item not in prior)
        raw = append_selected_sequence_step(draft, _identity(variant), DEBUG_CHECKPOINT_KIND,
                                            None, None, None, None, subtitle=marker)
    return story, raw


def verify_model(raw):
    doc = parse_document(raw)
    for verb, direction, mode, _ in CASES:
        [seq] = [item for item in doc.interaction_sequences
                 if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb)]
        assert seq.steps[CARD] == QueuedActorTurnStep(FIGURE, direction)
        if mode is not None:
            assert seq.steps[0] == ActorTurnPolicyStep(FIGURE, mode == RELEASE_FIGURE_FACING_KIND)


def observe(output: Path, process):
    log = output / "scummvm.log"
    marks = []
    for verb, _, _, marker in CASES:
        click(VERBS[verb])
        click(PANELS["status"][2])
        time.sleep(2.2)
        click((310, 534))
        click(PANELS["status"][2])
        marks.append(marker)
        limit = time.monotonic() + 10
        while process.poll() is None and time.monotonic() < limit:
            seen = re.findall(r"DEBUG: (AS_TURN_(?:WEST|LOCKED|EAST))", log.read_text(errors="replace"))
            if seen == marks:
                break
            time.sleep(.10)
        else:
            raise AssertionError((marks, log.read_text(errors="replace")[-2000:]))
    return {"guard_markers": marks}

