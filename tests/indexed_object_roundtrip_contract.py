"""Contract for the later applied exact-object import, independent of its model fields."""

from dataclasses import replace

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_indexed_object_review import review_indexed_object
from adventure_studio.studio_indexed_room_background import prepare_indexed_background
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from indexed_object_slot_fixture import ROOM, OBJECT, create, exact_png


def require_lossless_object_roundtrip(story, native, apply, *, png=False):
    """Call the approved import, save/reopen, then force the ordinary Story composition."""
    fixture = create(native)
    original = prepare_indexed_background(native,ROOM,fixture.background.bmp()).project
    artwork = fixture.note_a
    source = exact_png(artwork) if png else artwork.bmp()
    review = review_indexed_object(original,source,ROOM,OBJECT,1)
    updated = apply(original,source,ROOM,OBJECT,1,review.ticket)
    saved_story,saved_native = parse_studio_project(canonical_studio_project(story,updated))
    reopened = parse_document(compose_story_project(saved_story,saved_native))
    unchanged = parse_document(original)
    assert saved_story == story
    before = next(r for r in unchanged.rooms if r.name == ROOM)
    after = next(r for r in reopened.rooms if r.name == ROOM)
    original_note = next(h for h in before.hotspots if h.id == OBJECT)
    keyed_note = next(h for h in after.hotspots if h.id == OBJECT)
    assert keyed_note.sprite_pixels == artwork.indices, (
        "Recomposition lost exact object palette indices",
        keyed_note.sprite_pixels.count(fixture.original_index),
        keyed_note.sprite_pixels.count(fixture.alias_index),
    )
    assert keyed_note.x == original_note.x and keyed_note.y == original_note.y
    assert keyed_note.object_zplane_pixels == original_note.object_zplane_pixels
    assert tuple(h for h in after.hotspots if h.id != OBJECT) == tuple(
        h for h in before.hotspots if h.id != OBJECT
    )
    assert replace(after,hotspots=before.hotspots) == before
    assert replace(reopened,rooms=tuple(before if r.name == ROOM else r for r in reopened.rooms)) == unchanged
    return reopened
