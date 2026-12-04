"""Contract-first reuse of the existing native object movement authoring path."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import MoveObjectStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project

SOURCE = "ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37"
ROOM = "LanternRoom"
MOVER = "LampCover"
OLD = (160, 64)
NEW = (104, 64)
MOVEMENT = (("LightSwitch", "Open", NEW), (MOVER, "Open", OLD))


def check(source):
    saved = source.read_text()
    assert sha256(saved.encode()).hexdigest() == SOURCE
    story, raw = parse_studio_project(saved)
    original = parse_document(compose_story_project(story, raw))
    lantern = next(r for r in original.rooms if r.name == ROOM)
    lamp = next(h for h in lantern.hotspots if h.id == MOVER)
    assert (lamp.x, lamp.y, lamp.width, lamp.height) == (*OLD, 16, 16)
    assert lamp.sprite_pixels is not None and not lamp.pickup and lamp.exit_destination is None
    original_verbs = {(q.hotspot_id, q.verb) for q in original.interaction_sequences if q.room == ROOM}
    assert {("LightSwitch", "Pull"), ("LightSwitch", "Push")} <= original_verbs
    for target, verb, (x, y) in MOVEMENT:
        assert (target, verb) not in original_verbs
        raw = append_sequence_step(raw, ROOM, target, verb, "Objekt versetzen", None, None, MOVER, None, x=x, y=y)
    new_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
    assert new_story == story
    changed = parse_document(compose_story_project(story, reopened))
    added = tuple(q for q in changed.interaction_sequences if q not in original.interaction_sequences)
    assert {(q.hotspot_id, q.verb, q.steps) for q in added} == {
        (target, verb, (MoveObjectStep(MOVER, x, y),)) for target, verb, (x, y) in MOVEMENT
    }
    assert replace(changed, interaction_sequences=tuple(q for q in changed.interaction_sequences
                                                       if q not in added)) == original
    code = inject_interaction_sequences(scummc_room_source(lantern), lantern.name,
                                        changed.interaction_sequences, changed.actors, changed.costumes,
                                        lantern, changed.sound_assets)
    for x, y in (OLD, NEW):
        assert f"drawObjectAt({MOVER},{x//8},{y//8});" in code
    print("Existing typed movement API retains the entire original Lighthouse plus two free verbs.")
    return story, changed


if __name__ == "__main__":
    check(Path(sys.argv[1]))
