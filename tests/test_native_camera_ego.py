"""After a cutaway the camera can return to the actual playable character."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_step_fields, set_sequence_skippable,
)

TARGET = ("Harbor", "Door", "Pull")
KEY = "|".join(TARGET)


class NativeCameraEgoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_return_cuts_back_to_dynamic_player_and_preserves_escape(self):
        raw = append_sequence_step(self.raw, *TARGET, "Kamera direkt setzen", None, None, None, 1, x=480)
        raw = append_sequence_step(raw, *TARGET, "Kamera folgt Spielfigur", None, None, None, 1)
        raw = set_sequence_skippable(raw, KEY, True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, KEY, 1)[:2], ("Kamera folgt Spielfigur", None))
        room = next(r for r in doc.rooms if r.name == TARGET[0])
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors,
                                            doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertLess(code.index("setCameraAt(480);"), code.index("cameraFollowActor(VAR_EGO);", code.index("setCameraAt(480);")))
        # Original room entry once, normal action and independent Escape once each.
        self.assertEqual(code.count("cameraFollowActor(VAR_EGO);"), 3)
        self.assertEqual(code.count("getActorRoom(VAR_EGO) == VAR_ROOM"), 2)

    def test_named_target_stays_valid_and_empty_target_is_not_implicit_player(self):
        raw = append_sequence_step(self.raw, *TARGET, "Kamera folgt Actor",
                                   "SpeakerHarborMaster", None, None, 1)
        self.assertEqual(sequence_step_fields(raw, KEY, 0)[:2], ("Kamera folgt Actor", "SpeakerHarborMaster"))
        for bad in (None, "NotADeclaredActor", "VAR_EGO"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                append_sequence_step(self.raw, *TARGET, "Kamera folgt Actor", bad, None, None, 1)
