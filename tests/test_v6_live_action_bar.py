"""Removing an action frees its native slot, unlike hiding it."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
REMOVE = "Spielaktion aus der Leiste entfernen"
RESTORE = "Spielaktion wieder in die Leiste einsetzen"


class NativeLiveActionBarTest(TestCase):
    def test_native_slot_hooks_preserve_other_verbs_and_project_defaults(self):
        from adventure_studio.scumm_custom_verbs import ActionBarSlotStep, CustomVerb, install_custom_verbs

        scanner, checker = "ASCustomVerb0", "ASCustomVerb1"
        source = ("        setCurrentVerb(invUp);\n"
                  "        undim(vrb);\n"
                  "        if(isAnyOf(cmd,[Close, TalkTo, Pull ])) {\n"
                  "        dimInt(invObj,8);\n"
                  "    script defaultAction(int vrb, int objA, int objB) {\n")
        script, header = install_custom_verbs(
            source, "room ResRoom {", (CustomVerb(scanner, "Scanner", 10, 192, 122),
                                     CustomVerb(checker, "Pruefen", 55, 192, 118)),
            action_bar_verbs={scanner}, track_availability=True,
        )
        self.assertIn("script ASRemoveActionSlot(int action);", header)
        self.assertIn("script ASRestoreActionSlot(int action);", header)
        self.assertIn("killVerb();", script)
        self.assertIn("resetSntc(WalkTo);", script)
        self.assertIn(f"unless(ASRemovedActionSlot[{scanner}])", script)
        self.assertNotIn(f"unless(ASRemovedActionSlot[{checker}])", script)
        restore = script.split("script ASRestoreActionSlot(int action)", 1)[1]
        self.assertIn(f"if(action == {scanner})", restore)
        self.assertNotIn(f"if(action == {checker})", restore)
        for command in ('setVerbName("Scanner");', "setVerbXY(10,192);", "setVerbKey(122);",
                        f"ASVerbAvailability[{scanner}]"):
            self.assertIn(command, restore)
        self.assertIn(f"ASRemoveActionSlot({scanner})", ActionBarSlotStep("remove", scanner).scummc())
        self.assertIn(f"ASRestoreActionSlot({scanner})", ActionBarSlotStep("restore", scanner).scummc())

    def test_remove_and_restore_preserve_the_project_definition(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, scanner = save_custom_verb(raw, None, "Scannen", 10, 192, ord("z"))
        raw, unused = save_custom_verb(raw, None, "Pruefen", 55, 192, ord("v"))
        for trigger, operation in (("Open", REMOVE), ("Close", RESTORE)):
            raw = append_sequence_step(raw, ROOM, PANEL, trigger, operation,
                                       None, None, "verb:" + scanner, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 0)[3], "verb:" + scanner)
        self.assertEqual(sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Close", 0)[3], "verb:" + scanner)
        project = parse_document(reopened)
        self.assertEqual([(item.id, item.key) for item in project.custom_verbs],
                         [(scanner, ord("z")), (unused, ord("v"))])
        room = next(item for item in project.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, project.interaction_sequences,
                                               project.actors, project.costumes, room,
                                               inventory_rooms=project.rooms)
        self.assertIn(f"ResRoom::ASRemoveActionSlot({scanner});", emitted)
        self.assertIn(f"ResRoom::ASRestoreActionSlot({scanner});", emitted)
        self.assertNotIn(f"ResRoom::ASRemoveActionSlot({unused});", emitted)
