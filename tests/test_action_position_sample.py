from unittest import TestCase

from adventure_studio.scumm_action_position import SampleActionPositionStep


class ActionPositionSampleTest(TestCase):
    def test_scummc_uses_the_named_current_verb_for_each_native_axis(self):
        self.assertEqual(SampleActionPositionStep("X", "Open", "x").scummc(), "getVerbX(Open)")
        self.assertEqual(SampleActionPositionStep("Y", "ASCustomVerb0", "y").scummc(), "getVerbY(ASCustomVerb0)")

    def test_rejects_non_action_symbols_and_bad_axes(self):
        for verb, axis in (("WalkTo", "x"), ("Room", "x"), ("Open); shutdown(", "x"),
                           ("ASCustomVerb0", "z"), ("ASCustomVerb0", None)):
            with self.subTest(verb=verb, axis=axis), self.assertRaises(ValueError):
                SampleActionPositionStep("Coord", verb, axis)

    def test_probe_scene_roundtrips_with_two_named_and_independent_actions(self):
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from station_action_position_scenario import FIRST, MOMENT, PANEL, ROOM, SECOND, seed

        story, raw = seed()
        saved_story, saved_raw = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, saved_story)
        doc = parse_document(saved_raw)
        self.assertEqual(doc, parse_document(raw))
        self.assertEqual([(v.id, v.x, v.y) for v in doc.custom_verbs], [(FIRST, 75, 192), (SECOND, 152, 184)])
        scenes = [s for s in doc.interaction_sequences if (s.room, s.hotspot_id) == (ROOM, PANEL)]
        self.assertEqual(len([s for s in scenes if s.verb == "LookAt" and s.condition_variable == MOMENT[0][3]]), 2)

    def test_existing_interaction_form_reopens_and_emits_all_four_native_reads(self):
        from adventure_studio.scumm_action_position import ACTION_POSITION_KIND
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, remove_custom_verb, sequence_step_fields
        from station_action_position_scenario import MOMENT, PANEL, ROOM, SECOND, seed

        story, raw = seed()
        for _, verb, axis, name, _ in MOMENT:
            raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTION_POSITION_KIND, f"{verb}:{axis}",
                                       None, "var:" + name, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        for index, (_, verb, axis, name, _) in enumerate(MOMENT):
            fields = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", index)
            self.assertEqual((fields[0], fields[1], fields[3]), (ACTION_POSITION_KIND, f"{verb}:{axis}", "var:" + name))
            self.assertEqual(emitted.count(f"ASGameVar_{name} = getVerb{axis.upper()}({verb});"), 1)
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            remove_custom_verb(reopened, SECOND)
        with self.assertRaisesRegex(ValueError, "vorhandene Spielaktion"):
            append_sequence_step(reopened, ROOM, PANEL, "Open", ACTION_POSITION_KIND, "ASCustomVerb99:x",
                                 None, "var:OtherPosition", None)
