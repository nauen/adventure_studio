"""Ordinary cancellation preserves the current interaction's order."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields

KIND = "Andere laufende Abläufe sofort beenden"


class NativeStopOtherScripts(TestCase):
    def test_roundtrip_preserves_both_current_action_steps_and_exact_native_command(self):
        raw = canonical_json(GameDocument("CancelOtherScripts", (scrolling_fixture(), destination_fixture())))
        def append(kind, target=None, amount=None):
            nonlocal raw
            raw = append_sequence_step(raw, "Harbor", "Door", "Push", kind,
                                       None, None, target, amount)
        append("Spielvariable setzen", "var:BeforeCancel", 1)
        append(KIND)
        append("Spielvariable setzen", "var:AfterCancel", 2)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Push", 1)[0], KIND)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms)
        self.assertEqual(source.count("killAllScriptsExceptCurrent();"), 1)
        self.assertLess(source.index("ASGameVar_BeforeCancel = 1;"), source.index("killAllScriptsExceptCurrent();"))
        self.assertLess(source.index("killAllScriptsExceptCurrent();"), source.index("ASGameVar_AfterCancel = 2;"))
