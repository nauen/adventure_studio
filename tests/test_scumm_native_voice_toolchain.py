from dataclasses import replace
from pathlib import Path
from struct import pack
import tempfile
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_project import InteractionSequence, SoundAsset, VoiceLineStep, canonical_json
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_export import export_native_project
from test_palette_demo import PaletteDemoTests
from test_scumm_toolchain import fake_upstream


class NativeVoiceToolchainTest(unittest.TestCase):
    def setUp(self):
        game = PaletteDemoTests.game()
        room = game.rooms[0].name
        self.voc = original_voc_effect()
        self.marks = (42,94,143)
        self.document = replace(game, sound_assets=(SoundAsset("VoiceClip",room,self.voc),),
            interaction_sequences=(InteractionSequence(room,"Door","Pull",
                (VoiceLineStep("VoiceClip","Ready at 100%.", native_mouth_ticks=self.marks),),skippable=True),))
        self.raw = canonical_json(self.document)
        self.sou = b"SOU \0\0\0\0VCTL" + pack(">I3H",14,*self.marks) + self.voc

    def signalled_runner(self, sou):
        rooms=[]
        def runner(args, **kwargs):
            destination = Path(args[args.index("-o")+1])
            command = Path(args[0]).name
            if command == "sld":
                destination.with_suffix(".000").write_bytes(b"index")
                destination.with_suffix(".001").write_bytes(b"data")
                if sou is not None:
                    destination.with_suffix(".sou").write_bytes(sou)
            else:
                if command == "scc" and args[-1].endswith(".scc"):
                    rooms.append(Path(args[-1]).read_text())
                destination.write_bytes(b"compiled")
        return rooms, runner

    def test_exact_native_voice_link_and_zip_never_uses_sfx_for_tagged_spoken_line(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            fake_upstream(path/"scummc")
            tool=path/"scummc"/"soun"
            tool.touch()
            tool.chmod(0o755)
            sources,runner=self.signalled_runner(self.sou)
            zip_path=export_native_project(self.raw,path/"scummc",path/"game.zip",runner)
            with ZipFile(zip_path) as game:
                self.assertEqual(game.read("tentacle.sou"),self.sou)
            rendered=next(s for s in sources if "Ready at" in s)
            self.assertIn('voice ASNativeVoice0 = { "VoiceClip.voc", 42, 94, 143 };',rendered)
            self.assertIn('"%V{ASNativeVoice0}" "Ready at 100%%."',rendered)
            self.assertNotIn("startSound(VoiceClip)",rendered)
            self.assertIn("stopTalking();",rendered)

    def test_missing_or_mismatched_native_voice_never_publish_the_game_zip(self):
        for invalid in (None,self.sou[:-1]):
            with self.subTest(sou=invalid is not None), tempfile.TemporaryDirectory() as temp:
                path=Path(temp)
                fake_upstream(path/"scummc")
                tool=path/"scummc"/"soun"
                tool.touch()
                tool.chmod(0o755)
                _, runner=self.signalled_runner(invalid)
                with self.assertRaisesRegex(ValueError, "Sprachdatei"):
                    export_native_project(self.raw,path/"scummc",path/"game.zip",runner)
                self.assertFalse((path/"game.zip").exists())
