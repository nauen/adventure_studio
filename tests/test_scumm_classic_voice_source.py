import unittest

from adventure_studio.scumm_classic_voice import ClassicVoiceResource
from adventure_studio.scumm_classic_voice_link import ClassicClip, plan_classic_voice
from adventure_studio.scumm_classic_voice_source import (
    CLASSIC_VOICE_SLOT, emit_classic_voice_line, install_classic_voice_declarations,
)
from adventure_studio.scumm_assets import _scumm_string


class ClassicNativeVoiceSourceTest(unittest.TestCase):
    def test_scoped_declarations_have_single_explicit_anchor_after_parameters(self):
        plan = plan_classic_voice((ClassicClip("Office", "Assistant", (42,94,143),
                                  b"Creative Voice File\x1a" + bytes(range(32))),))
        source = 'room Office {\n    image = "Office.bmp";\n'+CLASSIC_VOICE_SLOT+'    object Desk;\n}\n'
        declarations = install_classic_voice_declarations(source, "Office", plan)
        self.assertIn(plan[0].resource.declaration(),declarations)
        self.assertLess(declarations.index("image ="),declarations.index("voice "))
        self.assertLess(declarations.index("voice "),declarations.index("object Desk"))
        self.assertEqual(install_classic_voice_declarations(source,"Cafe",plan),source)
        with self.assertRaisesRegex(ValueError,"Deklarationsstelle"):
            install_classic_voice_declarations(source.replace(CLASSIC_VOICE_SLOT,""),"Office",plan)

    def test_voice_tag_lives_outside_plain_authored_text_and_wait_uses_native_message(self):
        asset=ClassicVoiceResource("ASNativeVoice0","Speech.voc",(42,94,143))
        compiled=emit_classic_voice_line(asset,"SpeakerAssistant",_scumm_string("100% ready."),"    ")
        self.assertEqual(compiled,'    actorSay(SpeakerAssistant,"%V{ASNativeVoice0}" "100%% ready.");\n'
                                  '    waitForMessage();\n')
        self.assertIn('egoSay("%V{ASNativeVoice0}" "Hello.");',emit_classic_voice_line(
                      asset,None,_scumm_string("Hello."),"    "))
        self.assertNotIn("startSound",compiled)
