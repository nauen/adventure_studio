"""The future exact object art test must distinguish indices invisible in RGB."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_indexed_palette import read_indexed_artwork
from adventure_studio.studio_indexed_room_background import prepare_indexed_background
from adventure_studio.studio_project import parse_studio_project
from indexed_object_slot_fixture import ROOM, OBJECT, create


class ExactObjectSlotFixtureTest(unittest.TestCase):
    def test_equal_looking_notes_keep_different_native_indices(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        f = create(raw)
        a,b = [read_indexed_artwork(art.bmp()) for art in (f.note_a,f.note_b)]
        self.assertNotEqual(sha256(a.indices).hexdigest(),sha256(b.indices).hexdigest())
        self.assertEqual(a.preview().tobytes(),b.preview().tobytes())
        self.assertEqual(sum(x!=y for x,y in zip(a.indices,b.indices)),196)
        self.assertEqual(a.palette[f.original_index],a.palette[f.alias_index])
        baseline = next(r for r in parse_document(raw).rooms if r.name == ROOM)
        staged = prepare_indexed_background(raw,ROOM,f.background.bmp())
        updated = next(r for r in parse_document(staged.project).rooms if r.name == ROOM)
        self.assertEqual(updated.pixels,baseline.pixels)
        self.assertEqual(updated.hotspots,baseline.hotspots)
        self.assertEqual(staged.changed_slots,(f.alias_index,))
        bad=read_indexed_artwork(f.bad_note.bmp())
        self.assertNotEqual(updated.palette[f.alias_index],bad.palette[f.alias_index])
        base = next(n for n in baseline.hotspots if n.id==OBJECT)
        untouched = [i for i,v in enumerate(base.sprite_pixels) if v!=f.original_index]
        self.assertEqual(len(untouched),60)
        self.assertTrue(all(a.indices[i]==b.indices[i]==base.sprite_pixels[i] for i in untouched))
