from unittest import TestCase

from adventure_studio.scumm_room_box_queries import RoomBoxQuery, RoomBoxQueryKind as Kind


class RoomBoxQueriesTest(TestCase):
    def test_reads_real_native_geometry_and_current_flags(self):
        self.assertEqual(RoomBoxQuery(Kind.CONTAINS, (240, 110), 2).scummc(2),
                         "isInBox(240,110,2)")
        self.assertEqual(RoomBoxQuery(Kind.FIND, (-1, 200)).scummc(2), "getSpecialBox(-1,200)")
        self.assertEqual(RoomBoxQuery(Kind.ATTRIBUTES, box=2).scummc(2), "getBoxFlags(2)")

    def test_rejects_stale_box_before_native_indexing(self):
        for kind, point in ((Kind.CONTAINS, (8, 24)), (Kind.ATTRIBUTES, None)):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                RoomBoxQuery(kind, point, 2).scummc(1)

    def test_typed_operands_dont_inherit_other_modes(self):
        for args in ((Kind.FIND, (0, 0), 1), (Kind.ATTRIBUTES, (0, 0), 1),
                     (Kind.CONTAINS, (True, 1), 1), (Kind.CONTAINS, (5, 6), 255)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                RoomBoxQuery(*args)

    def test_removal_preserves_which_authored_area_is_referenced(self):
        query = RoomBoxQuery(Kind.CONTAINS, (9, 20), 3)
        self.assertEqual(query.after_box_removed(1).scummc(2), "isInBox(9,20,2)")
        self.assertIs(query.after_box_removed(4), query)
        with self.assertRaisesRegex(ValueError, "Laufbereich 3"):
            query.after_box_removed(3)
        search = RoomBoxQuery(Kind.FIND, (9, 20))
        self.assertIs(search.after_box_removed(1), search)

    def test_only_saved_operands_round_trip_for_each_mode(self):
        for query in (RoomBoxQuery(Kind.CONTAINS, (0, 90), 1),
                      RoomBoxQuery(Kind.FIND, (30, 90)),
                      RoomBoxQuery(Kind.ATTRIBUTES, box=2)):
            with self.subTest(query=query):
                self.assertEqual(RoomBoxQuery.from_fields(query.fields()), query)
        # Editor-only revision metadata must not become part of the save schema.
        with self.assertRaises(ValueError):
            RoomBoxQuery.from_fields({"kind": "attributes", "box": 2, "revision": "old"})

    def test_roundtrip_compiler_and_real_walkbox_removal_share_the_same_reference(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.scumm_room_box_queries import SampleRoomBoxStep
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import author_room_walkbox
        from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
        from station_live_state_notice_scenario import PANEL, ROOM, seed

        story, raw = seed()
        raw = author_room_walkbox(raw, ROOM, 2, "36,90; 64,90; 64,120; 36,120")
        seed_doc = parse_document(raw)
        sites = tuple(replace(item, steps=(*item.steps, SampleRoomBoxStep("PointHits",
                              RoomBoxQuery(Kind.CONTAINS, (36, 100), 2))))
                      if item.room == ROOM and item.hotspot_id == PANEL and item.verb == "Open" else item
                      for item in seed_doc.interaction_sequences)
        raw = canonical_json(replace(seed_doc, interaction_sequences=sites))
        with self.assertRaisesRegex(ValueError, "StatusPanel / Open"):
            remove_room_walkbox(raw, ROOM, 2)
        raw = remove_room_walkbox(raw, ROOM, 1)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn("ASGameVar_PointHits = isInBox(36,100,1);", emitted)

    def test_existing_action_form_roundtrips_all_three_and_rejects_an_old_polygon(self):
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.scumm_room_box_queries import ROOM_BOX_ACTIONS
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, author_room_walkbox, sequence_step_fields
        from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices
        from station_live_state_notice_scenario import PANEL, ROOM, seed

        story, raw = seed()
        old_choice, = (value for _, value in walkbox_condition_choices(parse_document(raw), ROOM))
        raw = author_room_walkbox(raw, ROOM, 2, "36,90; 64,90; 64,120; 36,120")
        choices = [value for _, value in walkbox_condition_choices(parse_document(raw), ROOM)]
        kinds = {mode: name for name, mode in ROOM_BOX_ACTIONS.items()}
        with self.assertRaisesRegex(ValueError, "Laufbereich"):
            append_sequence_step(raw, ROOM, PANEL, "Open", kinds[Kind.CONTAINS], old_choice,
                                 None, "var:Hit", None, 36, 100)
        fields = ((kinds[Kind.CONTAINS], choices[1], "var:Hit", 36, 100),
                  (kinds[Kind.FIND], None, "var:Box", 36, 100),
                  (kinds[Kind.ATTRIBUTES], choices[1], "var:Flags", None, None))
        for kind, selection, target, x, y in fields:
            raw = append_sequence_step(raw, ROOM, PANEL, "Open", kind, selection, None, target, None, x, y)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        for index, (kind, selection, target, x, y) in enumerate(fields, 1):
            actual = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", index)
            self.assertEqual((actual[0], actual[1], actual[3], actual[5], actual[6]), (kind, selection, target, x, y))
