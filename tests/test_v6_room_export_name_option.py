"""Only the explicit ordinary export option requests the real sld flag."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import compose_story_project
from test_scumm_toolchain import fake_upstream

SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story.json").read_text()


class NativeRoomNameOptionTest(unittest.TestCase):
    def test_existing_exports_keep_default_while_explicit_opt_in_reaches_only_sld(self):
        raw = compose_story_project(SAMPLE)
        with TemporaryDirectory() as work:
            folder = Path(work)
            upstream = folder / "scummc"
            fake_upstream(upstream)
            for options, needed in (({}, False), ({"write_room_names": True}, True)):
                calls = []
                def runner(args, **kw):
                    calls.append(args)
                    tool = Path(args[0]).name
                    target = Path(args[args.index("-o") + 1])
                    if tool == "sld":
                        target.with_suffix(".000").write_bytes(b"index")
                        target.with_suffix(".001").write_bytes(b"data")
                    else:
                        target.write_bytes(b"compiled")
                export_native_project(raw, upstream, folder / f"game-{needed}.zip",
                                      runner=runner, story_raw=SAMPLE, **options)
                linked, = [args for args in calls if Path(args[0]).name == "sld"]
                self.assertEqual("-write-room-names" in linked, needed)
                self.assertTrue(all("-write-room-names" not in args for args in calls if args is not linked))
                self.assertEqual(linked[linked.index("-key") + 1], "0x69")
