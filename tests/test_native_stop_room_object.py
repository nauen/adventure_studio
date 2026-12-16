"""A panel may cancel a different object's ordinary action, not an active scene."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from test_native_object_script_running import source_fixture


KIND = "Andere Objektaktion abbrechen"


def author(raw, target):
    return append_sequence_step(raw, "Service", "StatusPanel", "Close", KIND,
                                None, None, target, None)


class NativeStopRoomObjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw = source_fixture()

    def test_selected_target_is_canonical_and_emits_only_native_object_cancel(self):
        changed = author(self.raw, "AlarmPanel")
        _, reopened = parse_studio_project(canonical_studio_project(self.story, changed))
        self.assertEqual(changed, reopened)
        step = sequence_step_fields(reopened, "Service|StatusPanel|Close", 0)
        self.assertEqual((step[0], step[3]), (KIND, "AlarmPanel"))
        d = parse_document(reopened)
        room = next(r for r in d.rooms if r.name == "Service")
        compiled = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                d.interaction_sequences, d.actors, d.costumes, room,
                                                d.sound_assets, room_cues=d.room_cues)
        self.assertIn("if (getObjectOwner(AlarmPanel) == 15 && isRoomScriptRunning(AlarmPanel))", compiled)
        self.assertEqual(compiled.count("stopObjectScript(AlarmPanel);"), 1)
        self.assertNotIn("stopScript(AlarmPanel);", compiled)

    def test_rejects_self_foreign_and_non_authorable_target(self):
        for target in ("StatusPanel", "CoolingPanel", "Room::AlarmPanel"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "Objekt"):
                author(self.raw, target)

    def test_start_cancel_wait_and_activity_can_address_an_object_defined_later(self):
        from adventure_studio.studio_sequences import set_sequence_condition

        base = append_sequence_step(self.raw, "Service", "Door2", "Push", "Warten",
                                    None, None, None, 2)
        for kind, subject, amount in (("Andere Objektaktion auslösen", "Door2:Push", None),
                                      (KIND, "Door2", None),
                                      ("Auf Objektablauf warten", "Door2", 7),
                                      ("Aktivitätsbedingung", None, None)):
            with self.subTest(kind=kind):
                if subject is None:
                    changed = append_sequence_step(base, "Service", "StatusPanel", "Close", "Warten",
                                                   None, None, None, 1)
                    changed = set_sequence_condition(changed, "Service|StatusPanel|Close",
                                                     "native:room-object-script-running:Door2:running", None)
                else:
                    changed = append_sequence_step(base, "Service", "StatusPanel", "Close", kind,
                                                   None, None, subject, amount)
                d = parse_document(changed)
                room = next(r for r in d.rooms if r.name == "Service")
                original = scummc_room_source(room)
                self.assertLess(original.index("object StatusPanel {"), original.index("object Door2 {"))
                source = inject_interaction_sequences(original, room.name, d.interaction_sequences,
                                                      d.actors, d.costumes, room, d.sound_assets,
                                                      inventory_rooms=d.rooms)
                self.assertLess(source.index("    object Door2;"), source.index("object StatusPanel {"))
                self.assertEqual(source.count("    object Door2;"), 1)

    def test_followup_edit_cannot_make_any_target_variant_unsafe_to_cancel(self):
        d = parse_document(author(self.raw, "AlarmPanel"))
        victim = next(item for item in d.interaction_sequences
                      if (item.room, item.hotspot_id, item.verb) == ("Service", "AlarmPanel", "Pull"))
        for flag in ("skippable", "hide_cursor", "block_input", "pause_background"):
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "Szenenbedienung"):
                canonical_json(replace(d, interaction_sequences=tuple(
                    replace(item, **{flag: True}) if item is victim else item
                    for item in d.interaction_sequences)))


if __name__ == "__main__":
    unittest.main()
