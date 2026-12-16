"""Keep used indices and block stale or incompatible exact object previews."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.studio_indexed_room_background import prepare_indexed_background
from adventure_studio.studio_indexed_object_review import review_indexed_object, verify_indexed_object_review
from adventure_studio.studio_project import parse_studio_project
from indexed_object_slot_fixture import ROOM, OBJECT, create, exact_png


class IndexedObjectReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.base = parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        cls.f = create(cls.base)
        cls.raw = prepare_indexed_background(cls.base,ROOM,cls.f.background.bmp()).project

    def test_equal_looking_distinct_slots_are_both_preserved(self):
        a,b = [review_indexed_object(self.raw,v.bmp(),ROOM,OBJECT,1) for v in (self.f.note_a,self.f.note_b)]
        self.assertIn(self.f.original_index,a.used_indices)
        self.assertIn(self.f.alias_index,a.used_indices)
        self.assertEqual(a.artwork.indices,self.f.note_a.indices)
        self.assertEqual(b.artwork.indices,self.f.note_b.indices)
        self.assertEqual(verify_indexed_object_review(self.raw,self.f.note_a.bmp(),ROOM,OBJECT,1,a.ticket),a)
        for args in ((self.raw,self.f.note_b.bmp(),ROOM,OBJECT,1),
                     (self.base,self.f.note_a.bmp(),ROOM,OBJECT,1),
                     (self.raw,self.f.note_a.bmp(),ROOM,OBJECT,2),
                     (self.raw,self.f.note_a.bmp(),ROOM,"WorkshopKey",1)):
            with self.subTest(args=args[2:]),self.assertRaisesRegex(ValueError,"erneut prüfen"):
                verify_indexed_object_review(*args,a.ticket)

    def test_indexed_png_retains_alias_slots_but_needs_its_own_ticket(self):
        bmp = self.f.note_a.bmp()
        png = exact_png(self.f.note_a)
        reviewed_bmp = review_indexed_object(self.raw,bmp,ROOM,OBJECT,1)
        reviewed_png = review_indexed_object(self.raw,png,ROOM,OBJECT,1)
        self.assertEqual(reviewed_bmp.artwork.indices,reviewed_png.artwork.indices)
        self.assertEqual(reviewed_bmp.used_indices,reviewed_png.used_indices)
        with self.assertRaisesRegex(ValueError,"erneut prüfen"):
            verify_indexed_object_review(self.raw,png,ROOM,OBJECT,1,reviewed_bmp.ticket)

    def test_used_slots_must_match_indexes_but_unused_colors_need_not_match(self):
        with self.assertRaisesRegex(ValueError,rf"Palettenplätze.*{self.f.alias_index}"):
            review_indexed_object(self.raw,self.f.bad_note.bmp(),ROOM,OBJECT,1)
        with self.assertRaisesRegex(ValueError,rf"Palettenplätze.*{self.f.alias_index}"):
            review_indexed_object(self.base,self.f.note_a.bmp(),ROOM,OBJECT,1)
        original=self.f.note_a
        palette=list(original.palette)
        unused=next(i for i in range(len(palette)) if i not in set(original.indices))
        palette[unused]=tuple(255-v for v in palette[unused])
        changed=replace(original,palette=tuple(palette))
        self.assertEqual(review_indexed_object(self.raw,changed.bmp(),ROOM,OBJECT,1).artwork.indices,original.indices)

    def test_protects_the_selected_object_state_and_size(self):
        for state,message in ((2,"Dekorationsobjekt"),(3,"offenem Bild"),(True,"Objektbild-Zustand")):
            with self.subTest(state=state),self.assertRaisesRegex(ValueError,message):
                review_indexed_object(self.raw,self.f.note_a.bmp(),ROOM,OBJECT,state)
        with self.assertRaisesRegex(ValueError,"16 × 16"):
            review_indexed_object(self.raw,self.f.background.bmp(),ROOM,OBJECT,1)

    def test_roundtrip_contract_detects_an_unmarked_legacy_rgb_authoring_replace(self):
        from adventure_studio.scumm_project import canonical_json, parse_document
        from indexed_object_roundtrip_contract import require_lossless_object_roundtrip

        with TemporaryDirectory() as work:
            story,native = parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))

        def legacy_apply(raw, source, room_id, object_id, state, ticket):
            review = verify_indexed_object_review(raw,source,room_id,object_id,state,ticket)
            doc = parse_document(raw)
            return canonical_json(replace(doc,rooms=tuple(
                replace(room,hotspots=tuple(replace(h,sprite_pixels=review.artwork.indices,authored_sprite=True)
                                           if h.id==OBJECT else h for h in room.hotspots))
                if room.name==ROOM else room for room in doc.rooms
            )))

        for png in (False,True):
            with self.subTest(png=png),self.assertRaisesRegex(AssertionError,"196, 0"):
                require_lossless_object_roundtrip(story,native,legacy_apply,png=png)

    def test_exact_application_keeps_bmp_and_png_indices_after_a_fresh_story_roundtrip(self):
        from adventure_studio.studio_indexed_object_review import apply_indexed_object
        from indexed_object_roundtrip_contract import require_lossless_object_roundtrip

        with TemporaryDirectory() as work:
            story,native = parse_studio_project(author_project(EXAMPLE.read_text(),Path(work)))
        for png in (False,True):
            with self.subTest(png=png):
                document = require_lossless_object_roundtrip(story,native,apply_indexed_object,png=png)
                note=next(h for r in document.rooms if r.name==ROOM for h in r.hotspots if h.id==OBJECT)
                self.assertEqual(note.indexed_sprite_states,(1,))

    def test_graphics_package_changes_only_one_image_and_review_binds_all_masks(self):
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_indexed_object_review import apply_indexed_object

        selected = lambda doc: next(h for r in doc.rooms if r.name == ROOM for h in r.hotspots if h.id == OBJECT)
        before = parse_document(self.raw)
        existing = selected(before)
        masks = bytes([255] * 16 + [0] * 240)
        source = self.package(("ZP01.png", self.mask(masks)))
        review = review_indexed_object(self.raw, source, ROOM, OBJECT, 1)
        self.assertEqual(review.masks, (bytes([1] * 16 + [0] * 240),))
        changed = parse_document(apply_indexed_object(self.raw, source, ROOM, OBJECT, 1, review.ticket))
        updated = selected(changed)
        self.assertEqual(updated.image_state(1).pixels, self.f.note_a.indices)
        self.assertEqual(updated.image_state(1).masks, review.masks)
        self.assertEqual(updated, replace(existing.with_image_state(1, updated.image_state(1)),
                                          authored_sprite=True, indexed_sprite_states=(1,)))
        self.assertEqual(replace(changed, rooms=tuple(
            replace(r, hotspots=tuple(existing if h.id == OBJECT else h for h in r.hotspots))
            if r.name == ROOM else r for r in changed.rooms)), before)
        other = self.package(("ZP01.png", self.mask(bytes([255] * 256))))
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_indexed_object(self.raw, other, ROOM, OBJECT, 1, review.ticket)
        png = exact_png(self.f.note_b)
        current = apply_indexed_object(self.raw, source, ROOM, OBJECT, 1, review.ticket)
        checked = review_indexed_object(current, png, ROOM, OBJECT, 1)
        plain = apply_indexed_object(current, png, ROOM, OBJECT, 1, checked.ticket)
        self.assertEqual(selected(parse_document(plain)).image_state(1).masks, review.masks)

    def test_graphics_package_rejects_masks_it_cannot_import_exactly(self):
        valid = self.mask(bytes(256))
        for names, message in (
            ((("ZP02.png", valid),), "lückenlose"),
            ((("nested/ZP01.png", valid),), "lückenlose"),
            ((("ZP01.png", self.mask(bytes(64), (8, 8))),), "exakter Objektgröße"),
            ((("ZP01.png", self.mask(bytes([127] * 256))),), "schwarze oder weiße"),
            (tuple((f"ZP{i:02}.png", valid) for i in range(1, 6)), "vier Tiefenmasken"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                review_indexed_object(self.raw, self.package(*names), ROOM, OBJECT, 1)

    @staticmethod
    def mask(pixels, size=(16, 16)):
        from io import BytesIO
        from PIL import Image

        out = BytesIO()
        Image.frombytes("L", size, pixels).save(out, format="PNG")
        return out.getvalue()

    def package(self, *masks):
        from io import BytesIO
        from zipfile import ZipFile

        out = BytesIO()
        with ZipFile(out, "w") as archive:
            archive.writestr("objektbild.png", exact_png(self.f.note_a))
            for name, pixels in masks:
                archive.writestr(name, pixels)
        return out.getvalue()
