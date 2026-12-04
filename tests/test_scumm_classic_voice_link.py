from struct import pack
import unittest

from adventure_studio.scumm_classic_voice_link import (
    ClassicClip, plan_classic_voice, validate_classic_sou,
)


def raw_clip(room, ident, marks, samples):
    return ClassicClip(room, ident, marks, b"Creative Voice File\x1a" + bytes(samples))


def original_wire(resources):
    blocks = []
    for item in resources:
        marks = item.resource.marks
        blocks.append(b"VCTL"+pack(">I", 8+2*len(marks))
                      +b"".join(pack(">H", t) for t in marks)+item.voc)
    return b"SOU \0\0\0\0" + b"".join(blocks)


class ClassicVoiceLinkTest(unittest.TestCase):
    def test_scoped_plan_stable_and_same_assets_can_have_different_markers(self):
        a = raw_clip("Office","Speech",(42,94,143),range(1,81))
        b = raw_clip("Office","Speech",(),range(1,81))
        c = raw_clip("Cafe","Other",(2,),range(1,61))
        plan = plan_classic_voice((a,b,c,a), {"asnativevoice0"})
        self.assertEqual(plan, plan_classic_voice((c,a,b), {"asnativevoice0"}))
        self.assertEqual(len(plan),3)
        self.assertEqual(len({entry.resource.symbol.casefold() for entry in plan}),3)
        self.assertNotIn("asnativevoice0", {entry.resource.symbol.casefold() for entry in plan})
        self.assertEqual({e.resource.marks for e in plan if e.room=="Office"}, {(), (42,94,143)})
        self.assertEqual({e.resource.voc_filename for e in plan if e.room=="Office"},{ "Speech.voc" })

    def test_exact_vctl_and_original_voc_with_linker_order_not_assumed(self):
        a = raw_clip("Office","Speech",(42,94,143),range(1,81))
        b = raw_clip("Cafe","Other",(),range(1,61))
        plan = plan_classic_voice((a,b))
        reverse_tuple = tuple(reversed(plan))
        offsets = validate_classic_sou(original_wire(reverse_tuple), plan)
        self.assertEqual(offsets[0].offset,8)
        self.assertEqual([offset.symbol for offset in offsets],[e.resource.symbol for e in reverse_tuple])
        self.assertTrue(all(offset.audio_sha256 for offset in offsets))

    def test_absence_wrong_payload_and_truncation_are_distinct(self):
        clip=raw_clip("Office","Speech",(42,94,143),range(1,81))
        plan=plan_classic_voice((clip,))
        data=original_wire(plan)
        self.assertEqual(validate_classic_sou(None, ()), ())
        for invalid in (None, b"ABCD", data[:-1], data[:16]+b"\x00\x1a"+data[18:], data+b"data"):
            with self.subTest(data=invalid), self.assertRaises(ValueError):
                validate_classic_sou(invalid, plan)
        with self.assertRaises(ValueError):
            validate_classic_sou(data, ())
