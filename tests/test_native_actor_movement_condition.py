"""Station authors can branch immediately on genuine v6 actor motion."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, set_sequence_condition,
                                               sequence_choices, sequence_condition_form)


PANEL = ("Service", "StatusPanel", "Open")
OPEN = "|".join(PANEL)
ACTOR = "SpeakerRobot"
TARGET = f"native:actor-moving:{ACTOR}"


class NativeActorMovementConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_station_uses_native_motion_and_never_treats_absence_as_standing(self):
        raw = self.raw
        for moving, color in ((1, "#fa3060"), (0, "#30faf0")):
            raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 48, subtitle=color)
            choice = "moving" if moving else "standing"
            # What Chrome submits: named choice, even with stale number/comparator.
            raw = set_sequence_condition(raw, OPEN, f"{TARGET}:{choice}", 7, ">")
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        variants = [row for row in doc.interaction_sequences if
                    (row.room, row.hotspot_id, row.verb) == PANEL]
        self.assertEqual({row.condition_native.want for row in variants}, {False, True})
        forms = [sequence_condition_form(doc, identity)[:2] for _, identity in sequence_choices(raw)
                 if identity.startswith(OPEN)]
        self.assertCountEqual(forms, [(TARGET, 0), (TARGET, 1)])
        service = next(room for room in doc.rooms if room.name == PANEL[0])
        source = inject_interaction_sequences(
            scummc_room_source(service), service.name, doc.interaction_sequences,
            doc.actors, doc.costumes, service, (*doc.sound_assets, *doc.device_sound_assets),
            inventory_rooms=doc.rooms)
        for operator in ("==", "!="):
            self.assertIn(f"(getActorRoom({ACTOR}) == VAR_ROOM && isActorMoving({ACTOR}) {operator} 0)", source)
        self.assertIn("ASGameVar_AlarmAcknowledged", source)

    def test_missing_actor_is_rejected(self):
        raw = append_sequence_step(self.raw, *PANEL, "Raumfarbe setzen", None, None, None, 48, subtitle="#fa3060")
        with self.assertRaisesRegex(ValueError, "Figur des Projekts"):
            set_sequence_condition(raw, OPEN, "native:actor-moving:NotInProject", 1)
