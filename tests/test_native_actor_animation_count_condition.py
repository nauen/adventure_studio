"""RED: a normal Station interaction branches on the live costume marker."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_choices,
    sequence_condition_form, set_sequence_condition,
)


ACTOR = "SpeakerRobot"
PANEL = ("Service", "StatusPanel", "Close")
IDENTITY = "|".join(PANEL)
CONDITION = f"native:actor-animation-count:{ACTOR}"


class NativeActorAnimationCountConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_complementary_marker_branches_round_trip_and_emit_native_guard(self):
        raw = self.original
        for operator, color in (("<", "#fa3060"), (">=", "#30faf0")):
            raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle=color)
            raw = set_sequence_condition(raw, IDENTITY, CONDITION, 2, operator)
        story, reloaded = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        doc = parse_document(reloaded)
        forms = [sequence_condition_form(doc, identity)[:3]
                 for _, identity in sequence_choices(reloaded) if identity.startswith(IDENTITY)]
        self.assertCountEqual(forms, [(CONDITION, 2, "<"), (CONDITION, 2, ">=")])
        service = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(service), service.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, service,
                                            (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        for operator in ("<", ">="):
            self.assertIn(f"(getActorRoom({ACTOR}) == VAR_ROOM && getActorAnimCounter1({ACTOR}) {operator} 2)", source)
        self.assertIn("ASGameVar_AlarmAcknowledged", source)

    def test_touching_or_invalid_conditions_are_rejected(self):
        raw = append_sequence_step(self.original, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle="#fa3060")
        raw = set_sequence_condition(raw, IDENTITY, CONDITION, 2, ">=")
        _, key = next(choice for choice in sequence_choices(raw) if choice[1].startswith(IDENTITY + "|"))
        for target, value, operator, error in (
                (CONDITION, 2, "<=", "overlapping"),
                (CONDITION, 0.5, "<", "ganzzahligen"),
                ("native:actor-animation-count:MissingActor", 2, "<", "Figur des Projekts")):
            with self.subTest(target=target, value=value, operator=operator), self.assertRaisesRegex(ValueError, error):
                duplicate_sequence_variant(raw, key, target, value, operator=operator)

    def test_comparison_supports_the_full_native_unsigned_counter(self):
        from adventure_studio.scumm_native_predicates import (
            ActorAnimationCountPredicate, native_predicate_source,
        )

        self.assertIn(f"(getActorAnimCounter1({ACTOR}) - 32767 - 1) >= 32767",
                      native_predicate_source(ActorAnimationCountPredicate(ACTOR, ">=", 65535),
                                              (), actor_ids=(ACTOR,)))
        raw = append_sequence_step(self.original, *PANEL, "Raumfarbe setzen", None, None, None, 12, subtitle="#fa3060")
        raw = set_sequence_condition(raw, IDENTITY, CONDITION, 32767, ">=")
        _, key = next(choice for choice in sequence_choices(raw) if choice[1].startswith(IDENTITY + "|"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            duplicate_sequence_variant(raw, key, CONDITION, 32767, operator=">")
        with self.assertRaisesRegex(ValueError, "65535"):
            set_sequence_condition(raw, key, CONDITION, 65536, ">=")
