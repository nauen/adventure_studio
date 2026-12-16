from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_live_caption import CAPTION_APPLY_KIND, CAPTION_SET_KIND, caption_value_names
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, remove_custom_verb
from station_live_caption_scenario import ACTIONS, CAPTION, ROOM, VERB, seed


class LiveCaptionAuthoringTest(TestCase):
    def test_roundtrip_preserves_native_shared_text_and_explicit_apply(self):
        story, raw = seed()
        for target, verb, kind, value in ACTIONS:
            args = (CAPTION, None, "verb:" + VERB) if kind == CAPTION_APPLY_KIND else (None, None, CAPTION)
            raw = append_sequence_step(raw, ROOM, target, verb, kind, *args, None, subtitle=value)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertEqual(caption_value_names(doc), (CAPTION,))
        room = next(r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        for word in ("SUCHEN", "MESSEN"):
            self.assertIn(f'ASCaption_{CAPTION} = "{word}";', emitted)
        self.assertEqual(emitted.count(f"setVerbNameString(ASCaption_{CAPTION});"), 2)
        self.assertEqual(emitted.count(f"undim(ASCaption_{CAPTION});"), 1)
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            remove_custom_verb(reopened, VERB)
