from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_zone_trigger import WalkZoneTrigger, emit_zone_watcher
from adventure_studio.studio_sequences import author_room_walkbox, edit_room_cue_action, save_room_cue
from adventure_studio.studio_walkbox_exchange import export_room_walkbox_exchange, preview_room_walkbox_exchange
from adventure_studio.studio_walkbox_history import WalkboxHistory, record_walkbox_edit, redo_walkbox_edit, undo_walkbox_edit
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from check_v6_walkbox_edge_probe import seed


class RoomZoneTriggerTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = seed()

    def author(self, edge="enter", box=2, actor="SpeakerRobot"):
        design, cue = save_room_cue(self.raw, "Service", None, "Wartungszugang", scope="room",
                                    zone_trigger=WalkZoneTrigger(edge, box, actor))
        return edit_room_cue_action(design, "Service", cue, "steps", "append", kind="Spielvariable setzen",
                                    target_id="var:ZoneStatus", amount=1), cue

    def test_roundtrip_compiles_one_cooperative_watcher_and_stops_it_on_room_exit(self):
        raw, cue = self.author()
        self.assertIn('"zone_trigger":{"actor":"SpeakerRobot","box":2,"edge":"enter"}', raw)
        doc = parse_document(raw)
        self.assertEqual(len([c for c in doc.room_cues if c.zone_trigger is not None]), 1)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, room, doc.sound_assets,
                                              inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("ASZonePrevious = (getActorRoom(SpeakerRobot) == VAR_ROOM && getActorWalkBox(SpeakerRobot) == 2);", source)
        body = source.split("local script ASZoneWatch0()", 1)[1].split("    }\n", 1)[0]
        self.assertLess(body.index("breakScript();"), body.index("ASZonePrevious ="))
        self.assertIn("if (ASZoneNow != ASZonePrevious)", body)
        self.assertIn("if (ASZoneNow)", body)
        entry = source.split("local script entry()", 1)[1]
        self.assertIn("ASZoneWatch0();", entry)
        self.assertIn("if (isScriptRunning(ASZoneWatch0)) stopScript(ASZoneWatch0);", source)
        emptied, _ = save_room_cue(raw, "Service", cue, "Wartungszugang", zone_trigger="")
        self.assertNotIn('"zone_trigger"', emptied)

    def test_switching_the_controlled_figure_resamples_without_a_false_crossing(self):
        for edge in ("enter", "leave"):
            with self.subTest(edge=edge):
                trigger = WalkZoneTrigger(edge, 2)
                source = emit_zone_watcher("Watch", trigger, "                    StartCue();\n")
                # The initial sample and each changed player establish a baseline;
                # only the current actor crossing a box edge starts the cue.
                self.assertIn("ASZoneActor = VAR_EGO;\n        ASZonePrevious = ", source)
                self.assertIn(
                    "if (ASZoneActor != VAR_EGO) {\n"
                    "                ASZoneActor = VAR_EGO;\n"
                    "                ASZonePrevious = ASZoneNow;\n"
                    "            } else if (ASZoneNow != ASZonePrevious) {",
                    source,
                )
                condition = "ASZoneNow" if edge == "enter" else "!ASZoneNow"
                self.assertIn(f"if ({condition}) {{\n                    StartCue();", source)
        fixed = emit_zone_watcher("Watch", WalkZoneTrigger("enter", 2, "SpeakerRobot"), "")
        self.assertNotIn("ASZoneActor", fixed)

    def test_zone_trigger_cannot_be_global_or_retargeted_silently(self):
        for zone, other in ((WalkZoneTrigger("enter", 3), {}), (WalkZoneTrigger("enter", 1, "Missing"), {}),
                            (WalkZoneTrigger("enter", 1), {"scope": "game"}),
                            (WalkZoneTrigger("enter", 1), {"start_on_entry": True})):
            with self.subTest(zone=zone, other=other), self.assertRaises(ValueError):
                save_room_cue(self.raw, "Service", None, "Nicht gültig", zone_trigger=zone, **other)
        raw, _ = self.author()
        with self.assertRaisesRegex(ValueError, "startet den Hintergrundablauf"):
            remove_room_walkbox(raw, "Service", 2)
        smaller = remove_room_walkbox(raw, "Service", 1)
        item = next(c for c in parse_document(smaller).room_cues if c.zone_trigger)
        self.assertEqual(item.zone_trigger.box, 1)
        history = record_walkbox_edit(WalkboxHistory(), raw, smaller, "Service")
        restored, history = undo_walkbox_edit(history, smaller, "Service")
        self.assertEqual(next(c for c in parse_document(restored).room_cues if c.zone_trigger).zone_trigger.box, 2)
        again, _ = redo_walkbox_edit(history, restored, "Service")
        self.assertEqual(again, smaller)
        changed = author_room_walkbox(raw, "Service", 2, "160,75;305,75;305,144;160,144")
        with self.assertRaisesRegex(ValueError, "Laufbereich für den Hintergrundablauf"):
            preview_room_walkbox_exchange(raw, "Service", export_room_walkbox_exchange(changed, "Service"))
