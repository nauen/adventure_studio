"""Contract for changing the active Professor action panel without losing its state."""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_professor import EXAMPLE, author_project

SAVE = "Spielverb in Aktionssatz ablegen"
RESTORE = "Spielverb aus Aktionssatz wiederherstellen"
DELETE = "Spielverb aus Aktionssatz löschen"
ROOM = "Office"
HOTSPOT = "Assistant"
GROUP = "Gespräch im Büro"


class VerbSetContract(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(cls.raw)
        assert any(h.id == HOTSPOT for r in doc.rooms if r.name == ROOM for h in r.hotspots)

    def test_move_restore_and_delete_the_same_saved_verb_without_touching_neighbors(self):
        raw = self.raw
        for verb, kind in (("Pull", SAVE), ("Push", RESTORE), ("Close", DELETE)):
            raw = append_sequence_step(raw, ROOM, HOTSPOT, verb, kind, None, None,
                                       "verb:Open", None, subtitle=GROUP)
        story, reloaded = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        self.assertEqual(reloaded, raw)
        for verb, kind in (("Pull", SAVE), ("Push", RESTORE), ("Close", DELETE)):
            fields = sequence_step_fields(reloaded, f"{ROOM}|{HOTSPOT}|{verb}", 0)
            self.assertEqual((fields[0], fields[3], fields[8]), (kind, "verb:Open", GROUP))
        doc = parse_document(reloaded)
        room = next(r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               room, inventory_rooms=doc.rooms)
        slots = [re.search(rf"{command}\(Open,\s*Open,\s*([1-9][0-9]*)\);", emitted)
                 for command in ("saveVerbs", "restoreVerbs", "deleteVerbs")]
        self.assertTrue(all(slots), emitted)
        ids = {int(match.group(1)) for match in slots}
        self.assertEqual(len(ids), 1)
        self.assertLess(next(iter(ids)), 256)

    def test_empty_named_set_is_rejected_without_using_active_slot_zero(self):
        with self.assertRaisesRegex(ValueError, "Aktionssatz"):
            append_sequence_step(self.raw, ROOM, HOTSPOT, "Pull", SAVE,
                                 None, None, "verb:Open", None, subtitle=" ")
