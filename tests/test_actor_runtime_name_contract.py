"""A named actor can reveal a new identity without remapping a room object."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_choices
from examples.build_station import EXAMPLE, author_project


class ActorRuntimeNameContractTest(unittest.TestCase):
    def test_normal_actor_action_roundtrips_and_renames_only_the_selected_actor(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        initial = parse_document(raw)
        actor = next(item for item in initial.actors if item.room == "Service")
        updated = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Figur umbenennen",
                                       actor.id, None, None, None, subtitle="Identität 50%")
        _, snapshot = parse_studio_project(canonical_studio_project(story, updated))
        actual = parse_document(snapshot)
        self.assertEqual(actual.actors, initial.actors)
        record = next(seq for seq in json.loads(canonical_json(actual))["interaction_sequences"]
                      if (seq["room"], seq["hotspot_id"], seq["verb"]) == ("Service", "StatusPanel", "Open"))
        self.assertEqual(record["steps"][-1], {"type": "rename_actor", "actor_id": actor.id,
                                              "name": "Identität 50%"})
        self.assertTrue(any(label.startswith("Service / StatusPanel / Open")
                            for label, _ in sequence_choices(snapshot)))
        room = next(item for item in actual.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            actual.interaction_sequences, actual.actors, actual.costumes,
                                            room, actual.sound_assets, SimpleNamespace(byte_for=lambda ch: ord(ch)),
                                            inventory_rooms=actual.rooms,
                                            room_cues=actual.room_cues)
        self.assertIn(f"setCurrentActor({actor.id});", source)
        self.assertIn("setActorName(", source)
        self.assertIn("50%%", source)
        self.assertIn("setCurrentActor(VAR_EGO);", source)
        self.assertNotIn("setObjectName(StatusPanel,", source)

    def test_bad_actor_and_non_labels_are_not_silently_saved(self):
        with TemporaryDirectory() as work:
            _story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        def rename(actor, name):
            return append_sequence_step(raw, "Service", "StatusPanel", "Open", "Figur umbenennen",
                                        actor, None, None, None, subtitle=name)
        with self.assertRaisesRegex(ValueError, "vorhandene Figur"):
            rename("NoSuchActor", "Valid name")
        with self.assertRaisesRegex(ValueError, "nicht leer"):
            rename("SpeakerRobot", "   ")
        with self.assertRaisesRegex(ValueError, "Steuerzeichen"):
            rename("SpeakerRobot", "Name\x01")

    def test_escape_replays_only_the_final_name_of_each_figure(self):
        from adventure_studio.studio_sequences import set_sequence_skippable
        with TemporaryDirectory() as work:
            _story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        for text in ("Cover", "Real name"):
            raw = append_sequence_step(raw, "Service", "StatusPanel", "Open", "Figur umbenennen",
                                       "SpeakerRobot", None, None, None, subtitle=text)
        raw = set_sequence_skippable(raw, "Service|StatusPanel|Open", True)
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, doc.sound_assets, inventory_rooms=doc.rooms,
                                             room_cues=doc.room_cues)
        self.assertEqual(source.count('setActorName("Cover");'), 1)
        self.assertEqual(source.count('setActorName("Real name");'), 2)
