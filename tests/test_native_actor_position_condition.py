"""Next vertical slice: two branches use real room coordinates, not flags."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, duplicate_sequence_variant, sequence_choices,
                                               sequence_condition_form, set_sequence_condition)


ACTOR = "SpeakerRobot"
CASES = (
    (("Service", "StatusPanel", "Close"), "x", 172, "getObjectX"),
    (("Service", "AlarmPanel", "Close"), "y", 116, "getObjectY"),
)


class NativeActorPositionConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_complementary_position_variants_survive_reopen_and_emit_native_coordinates(self):
        raw = self.original
        for panel, axis, threshold, _ in CASES:
            identity = "|".join(panel)
            condition = f"native:actor-position-{axis}:{ACTOR}"
            for operator, color in (("<", "#fa3060"), (">=", "#30faf0")):
                raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None, None, 12, subtitle=color)
                raw = set_sequence_condition(raw, identity, condition, threshold, operator)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        svc = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(
            scummc_room_source(svc), svc.name, doc.interaction_sequences,
            doc.actors, doc.costumes, svc, (*doc.sound_assets, *doc.device_sound_assets),
            inventory_rooms=doc.rooms)
        for panel, axis, threshold, builtin in CASES:
            with self.subTest(axis=axis):
                identity = "|".join(panel)
                condition = f"native:actor-position-{axis}:{ACTOR}"
                values = [sequence_condition_form(doc, location)[:3]
                          for _, location in sequence_choices(raw) if location.startswith(identity)]
                self.assertCountEqual(values, [(condition, threshold, "<"), (condition, threshold, ">=")])
                for operator in ("<", ">="):
                    self.assertIn(f"(getActorRoom({ACTOR}) == VAR_ROOM && {builtin}({ACTOR}) {operator} {threshold})",
                                  source)
        self.assertIn("ASGameVar_AlarmAcknowledged", source)

    def test_touching_numeric_branches_may_not_both_match(self):
        panel, axis, threshold, _ = CASES[0]
        target = f"native:actor-position-{axis}:{ACTOR}"
        raw = append_sequence_step(self.original, *panel, "Raumfarbe setzen", None, None, None, 12,
                                   subtitle="#fa3060")
        identity = "|".join(panel)
        raw = set_sequence_condition(raw, identity, target, threshold, ">=")
        _, key = next(choice for choice in sequence_choices(raw) if choice[1].startswith(identity + "|"))
        for other, value, operator, error in (
                (target, threshold, "<=", "overlapping"),
                (target, 0.5, "<", "ganzzahligen"),
                (target, 32768, "<", "Raumkoordinate"),
                ("native:actor-position-x:UnknownActor", 5, "<", "Figur des Projekts")):
            with self.subTest(other=other, value=value, operator=operator), self.assertRaisesRegex(ValueError, error):
                duplicate_sequence_variant(raw, key, other, value, operator=operator)

    def test_station_fixture_uses_unused_interactions_and_real_route_coordinates(self):
        doc = parse_document(self.original)
        npc = next(actor for actor in doc.actors if actor.id == ACTOR)
        self.assertEqual((npc.room, npc.x, npc.y), ("Service", 288, 135))
        preexisting = {(seq.room, seq.hotspot_id, seq.verb) for seq in doc.interaction_sequences}
        self.assertFalse(any(panel in preexisting for panel, *_ in CASES))
        self.assertIn(("Service", "StatusPanel", "Push"), preexisting)
        self.assertIn(("Service", "AlarmPanel", "Push"), preexisting)
