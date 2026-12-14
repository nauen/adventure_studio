from types import SimpleNamespace
from unittest import TestCase

from adventure_studio.scumm_room_notice import NoticePart, RoomNoticeStep, emit_room_notice


class NativeNoticeNameBindingsTest(TestCase):
    def test_reads_live_names_with_distinct_operands_before_the_first_yield(self):
        verb = NoticePart("verb-name", "Open")
        item = NoticePart("object-name", "Relay")
        actor = NoticePart("actor-name", "Guard")
        notice = RoomNoticeStep("", parts=(verb, NoticePart("text", ": %n "), item, actor, item))
        bindings = {verb: ("Open", 4), item: ("Relay", 7), actor: ("Guard", 12)}
        self.assertEqual(notice.live_name_references(), (verb, item, actor))
        self.assertEqual(emit_room_notice(notice, "", live_name=bindings.__getitem__), (
            'printBegin();\n'
            'ASNoticeNameOperand_0 = Open;\n'
            'ASNoticeNameOperand_1 = Relay;\n'
            'ASNoticeNameOperand_2 = Guard;\n'
            'print("%v{ASNoticeNameOperand_0}: %%n %n{ASNoticeNameOperand_1}'
            '%n{ASNoticeNameOperand_2}%n{ASNoticeNameOperand_1}");\n'
            'waitForMessage();\nprintBegin();\n'
        ))
        with self.assertRaisesRegex(ValueError, "geprüften nativen Verweis"):
            emit_room_notice(notice, "")

    def test_expanded_bytes_count_every_occurrence_and_use_the_project_bound(self):
        item = NoticePart("object-name", "Relay")
        actor = NoticePart("actor-name", "Guard")
        notice = RoomNoticeStep("", parts=(item, actor, item, NoticePart("text", "é")))
        byte_for = lambda c: 128 if c == "é" else ord(c)
        emit_room_notice(notice, "", byte_for, live_name=lambda p: (p.value, 170))  # 511 bytes
        with self.assertRaisesRegex(ValueError, "511 SCUMM-Textbytes"):
            emit_room_notice(notice, "", byte_for,
                             live_name=lambda p: (p.value, 171 if p == actor else 170))
        for kind in ("verb-name", "actor-name", "object-name"):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "vorhandene"):
                NoticePart(kind, 'Fake};')

    def test_project_roundtrip_and_renderer_resolve_regular_editor_targets(self):
        from dataclasses import replace
        from check_v6_composed_room_notice import PANEL, ROOM, seed
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_notice_name_bindings import NoticeNameBindings, notice_name_slots
        from adventure_studio.scumm_project import canonical_json, parse_document

        _, raw = seed()
        document = parse_document(raw)
        sequence = next(s for s in document.interaction_sequences
                        if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))

        def with_parts(*parts):
            edited = replace(sequence, steps=(RoomNoticeStep("", parts=parts),))
            return replace(document, interaction_sequences=tuple(
                edited if s is sequence else s for s in document.interaction_sequences))

        game = parse_document(canonical_json(with_parts(
            NoticePart("verb-name", "Open"), NoticePart("object-name", PANEL),
            NoticePart("actor-name", "Ego"))))
        names = NoticeNameBindings(game)
        room = next(room for room in game.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                game.interaction_sequences, game.actors, game.costumes,
                                                room, game.sound_assets, inventory_rooms=game.rooms,
                                                voice_charset=SimpleNamespace(byte_for=lambda c: 128 if c == "ü" else 129 if c == "ö" else ord(c)),
                                                room_cues=game.room_cues, notice_names=names)
        self.assertEqual(len(notice_name_slots(game)), 3)
        self.assertIn(f"ASNoticeNameOperand_1 = {PANEL};", emitted)
        self.assertIn("ASNoticeNameOperand_2 = VAR_EGO;", emitted)
        self.assertIn('print("%v{ASNoticeNameOperand_0}%n{ASNoticeNameOperand_1}%n{ASNoticeNameOperand_2}");', emitted)
        with self.assertRaisesRegex(ValueError, "Objekt dieses Raums"):
            canonical_json(with_parts(NoticePart("object-name", "Missing")))
        bound = names.resolve(ROOM, NoticePart("object-name", PANEL))[1]
        with self.assertRaisesRegex(ValueError, "511 SCUMM-Textbytes"):
            canonical_json(with_parts(NoticePart("text", "x" * (512 - bound)),
                                      NoticePart("object-name", PANEL)))


    def test_player_name_uses_the_active_actor_and_bounds_names_after_a_switch(self):
        from adventure_studio.scumm_notice_name_bindings import NoticeNameBindings
        from adventure_studio.scumm_player_switch import SwitchPlayerStep
        from adventure_studio.scumm_project import RenameActorStep

        sequence = SimpleNamespace(room="Service", steps=(
            SwitchPlayerStep("Guard"), RenameActorStep("Guard", "Night supervisor"),
        ))
        game = SimpleNamespace(rooms=(), actors=(
            SimpleNamespace(id="Guard", display_name="Guard"),
            SimpleNamespace(id="Other", display_name="Never the controlled actor"),
        ), verb_icons=(), custom_verbs=(), interaction_sequences=(sequence,))
        bindings = NoticeNameBindings(game)
        self.assertEqual(bindings.resolve("Service", NoticePart("actor-name", "Ego")),
                         ("VAR_EGO", len("Night supervisor")))
        self.assertEqual(bindings.resolve("Service", NoticePart("actor-name", "Guard")),
                         ("Guard", len("Night supervisor")))
