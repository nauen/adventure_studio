"""Centered extra text actions retain their semantic identity while showing an icon."""
import json
from unittest import TestCase

from adventure_studio.scumm_action_room_image import ACTION_ROOM_IMAGE_KIND, RESTORE_ACTION_LABEL_KIND
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_custom_verbs import install_custom_verbs
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND, VERB_SNAPSHOT_LABELS
from adventure_studio.scumm_verb_text_layout import TextLayoutSlots
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from check_v6_action_room_image import OBJECT, PANEL, ROOM, SCAN, SCAN_ID, fixture


def case(center=False):
    story, raw = fixture()
    if center:
        raw, _ = save_custom_verb(raw, SCAN_ID, SCAN, 124, 180, ord("z"), centered=True)
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", VERB_PRESENTATION_KIND,
                               None, None, "verb:" + SCAN_ID, None, direction="x")
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTION_ROOM_IMAGE_KIND,
                               OBJECT, None, "verb:" + SCAN_ID, None)
    for operation in ("save", "restore"):
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", VERB_SNAPSHOT_LABELS[operation],
                                   None, None, None, 11, snapshot_verbs=(SCAN_ID,))
        if operation == "save":
            raw = append_sequence_step(raw, ROOM, PANEL, "Close", RESTORE_ACTION_LABEL_KIND,
                                       None, None, "verb:" + SCAN_ID, None)
            raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Warten",
                                       None, None, None, 3)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", RESTORE_ACTION_LABEL_KIND,
                               None, None, "verb:" + SCAN_ID, None)
    return story, raw


class CenteredTextActionContract(TestCase):
    def test_roundtrip_keeps_optional_orientation_and_existing_bindings(self):
        story, raw = case(True)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertTrue(parse_document(reopened).custom_verbs[0].centered)
        self.assertEqual(parse_document(reopened), parse_document(raw))
        renamed, _ = save_custom_verb(reopened, SCAN_ID, "Pruefen", 124, 180, ord("z"))
        self.assertTrue(parse_document(renamed).custom_verbs[0].centered)
        left, _ = save_custom_verb(reopened, SCAN_ID, "Pruefen", 124, 180, ord("z"), centered=False)
        self.assertNotIn("centered", json.loads(left)["custom_verbs"][0])
        with self.assertRaisesRegex(ValueError, "Textposition"):
            save_custom_verb(reopened, SCAN_ID, SCAN, 124, 180, ord("z"), centered="center")

    def test_renderer_only_rebuilds_an_affected_active_slot(self):
        _, raw = case(True)
        d = parse_document(raw)
        room = next(r for r in d.rooms if r.name == ROOM)
        text_slots = TextLayoutSlots.for_project(d.custom_verbs, d.interaction_sequences)
        key = text_slots.active(SCAN_ID)
        stored = text_slots.saved(SCAN_ID, 11)
        self.assertEqual(text_slots.verbs, (SCAN_ID,))
        self.assertIn(f"int {stored};", text_slots.declarations())
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, d.interaction_sequences,
                                              d.actors, d.costumes, room, inventory_rooms=d.rooms,
                                              project_verbs=d.custom_verbs, text_slots=text_slots)
        self.assertIn(f"if({key}) {key} = 121;\n            setVerbKey(120);", source)
        self.assertRegex(source, rf"if\({key}\) \{{\s+setCurrentVerb\({SCAN_ID}\);"
                                 r"\s+setVerbOff\(\);\s+redrawVerb\(\);\s+initVerb\(\);")
        self.assertIn(f"setVerbKey({key}-1);", source)
        self.assertRegex(source, r"setVerbXY\(124,180\);\s+verbCenter\(\);")
        self.assertIn(f"{stored} = {key};", source)
        self.assertIn(f"{key} = {stored};", source)
        bootstrap = ("        setCurrentVerb(invUp);\n        undim(vrb);\n"
                     "        if(isAnyOf(cmd,[Close, TalkTo, Pull ])) {\n")
        configured, header = install_custom_verbs(bootstrap, "header", d.custom_verbs, text_slots=text_slots)
        self.assertIn(f"int {key};", header)
        self.assertIn(f"{key} = 123;", configured)
        self.assertRegex(configured, r"setVerbXY\(124,180\);\s+verbCenter\(\);")

    def test_legacy_and_text_only_custom_actions_do_not_allocate_mirror_state(self):
        _, raw = case(False)
        d = parse_document(raw)
        self.assertEqual(TextLayoutSlots.for_project(d.custom_verbs, d.interaction_sequences), TextLayoutSlots())
        room = next(r for r in d.rooms if r.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, d.interaction_sequences,
                                              d.actors, d.costumes, room, inventory_rooms=d.rooms,
                                              project_verbs=d.custom_verbs)
        self.assertNotIn("ASLayoutKey_", source)
        _, mixed = case(True)
        centered = parse_document(mixed).custom_verbs
        self.assertEqual(TextLayoutSlots.for_project(centered, ()), TextLayoutSlots())
