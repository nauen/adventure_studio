"""First-use contract for a palette-backed rectangle in the live game."""
import json
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step


class NativeScreenRectangle(TestCase):
    def contract(self, first, second, palette_index):
        # Extend a valid regular interaction, rather than a new export-only path.
        raw = canonical_json(GameDocument("ScreenSignal", (scrolling_fixture(), destination_fixture())))
        doc = json.loads(append_sequence_step(raw, "Harbor", "Door", "Push",
                                              "Warten", None, None, None, 1))
        doc["interaction_sequences"][0]["steps"][0] = {
            "type": "draw_screen_rectangle", "first": first, "second": second,
            "palette_index": palette_index,
        }
        return parse_document(json.dumps(doc))

    def test_native_inclusive_corners_and_palette_survive_round_trip(self):
        for first, second, color in (([42, 48], [46, 52], 255),
                                     ([46, 52], [42, 48], 0),
                                     ([42, 48], [42, 48], 7)):
            with self.subTest(first=first, second=second, color=color):
                doc = self.contract(first, second, color)
                self.assertEqual(parse_document(canonical_json(doc)), doc)
                room = doc.rooms[0]
                source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                      doc.interaction_sequences, doc.actors, doc.costumes,
                                                      room, inventory_rooms=doc.rooms)
                operands = ",".join(map(str, (*first, *second, color)))
                self.assertEqual(source.count(f"drawBox({operands});"), 1)
