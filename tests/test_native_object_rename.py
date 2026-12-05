"""The regular interaction form can reveal a more specific object name."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, object_rename_target_choices,
                                               sequence_step_fields, set_sequence_skippable)


INTERACTION = ("Harbor", "HarborNote", "Close")
KIND = "Objekt umbenennen"


class NativeObjectRenameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def append(self, target="HarborNote", name="Signalplan"):
        return append_sequence_step(self.raw, *INTERACTION, KIND, None, None, target, None,
                                    subtitle=name)

    def test_existing_note_roundtrip_keeps_rename_in_its_interaction(self):
        changed = self.append()
        saved = canonical_studio_project(self.story, changed)
        unchanged_story, reopened = parse_studio_project(saved)
        self.assertEqual(unchanged_story, self.story)
        fields = sequence_step_fields(reopened, "|".join(INTERACTION), 0)
        self.assertEqual((fields[0], fields[3], fields[8]), (KIND, "HarborNote", "Signalplan"))
        base_source, exported = self.source(reopened)
        self.assertNotIn("Signalplan", base_source)
        self.assertIn('setObjectName(HarborNote,"Signalplan");', exported)
        self.assertEqual(exported.count("Signalplan"), 1)

    def source(self, raw):
        document = parse_document(raw)
        room = next(room for room in document.rooms if room.name == INTERACTION[0])
        base = scummc_room_source(room)
        return base, inject_interaction_sequences(base, room.name, document.interaction_sequences,
                                                   document.actors, document.costumes, room,
                                                   inventory_rooms=document.rooms)

    def test_rename_can_target_another_object_declared_later_in_the_room(self):
        _, code = self.source(self.append(target="Door", name="Signalsteg"))
        self.assertLess(code.index("    object Door;"), code.index("    object HarborNote {"))
        self.assertLess(code.index('setObjectName(Door,"Signalsteg");'), code.index("    object Door {"))

    def test_literal_percent_and_escape_completion(self):
        changed = set_sequence_skippable(self.append(name="Signalplan 100%"),
                                         "|".join(INTERACTION), True)
        _, code = self.source(changed)
        self.assertEqual(code.count('setObjectName(HarborNote,"Signalplan 100%%");'), 2)

    def test_rename_requires_an_existing_room_object_and_nonempty_name(self):
        with self.assertRaisesRegex(ValueError, "Objekt|Ziel"):
            self.append(target="MissingObject")
        with self.assertRaisesRegex(ValueError, "(?i)name"):
            self.append(name="  ")


    def test_room_object_choices_use_names_and_disambiguate_only_collisions(self):
        document = parse_document(self.raw)
        choices = dict(object_rename_target_choices(document, "Harbor"))
        self.assertEqual(choices["Notiz"], "HarborNote")
        self.assertNotIn("Wire", choices.values())
        self.assertEqual(object_rename_target_choices(document, "NoRoom"), ())
        harbor = document.rooms[0]
        hotspots = tuple(replace(obj, label=label) if (label := {
            "Door": "Notiz", "WorkshopKey": "Notiz (HarborNote)",
        }.get(obj.id)) else obj for obj in harbor.hotspots)
        changed = replace(document, rooms=(replace(harbor, hotspots=hotspots), *document.rooms[1:]))
        choices = dict(object_rename_target_choices(changed, "Harbor"))
        self.assertEqual(choices["Notiz (Door)"], "Door")
        self.assertEqual(choices["Notiz (HarborNote)"], "WorkshopKey")
        self.assertEqual(choices["Notiz (HarborNote) (HarborNote)"], "HarborNote")
