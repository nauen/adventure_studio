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
