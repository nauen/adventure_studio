"""Contract for the later applied versioned room TRNS optional field."""

from dataclasses import replace

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_trns import room_trns_source
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project


def require_lossless_room_trns_roundtrip(story, raw, apply, room_id="Harbor"):
    """Blank, explicit 0 and 255 remain distinct before upstream compilation."""
    original = parse_document(compose_story_project(story,raw))
    control=next(room for room in original.rooms if room.name==room_id)
    for value in (None,0,18,255):
        edited=apply(raw,room_id,value)
        reopened_story,reopened_raw=parse_studio_project(canonical_studio_project(story,edited))
        reopened=parse_document(compose_story_project(reopened_story,reopened_raw))
        assert reopened_story==story
        selected=next(room for room in reopened.rooms if room.name==room_id)
        assert selected.room_trns_index==value
        assert replace(selected,room_trns_index=control.room_trns_index)==control
        assert replace(reopened,rooms=tuple(control if room.name==room_id else room for room in reopened.rooms))==original
        expected=room_trns_source(value)
        generated=scummc_room_source(selected)
        if expected:
            assert generated.count(expected)==1
            assert generated.replace(expected,"",1)==scummc_room_source(control)
        else:
            assert generated==scummc_room_source(control)
