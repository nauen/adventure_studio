"""The ordinary optional export copies exactly the successful linker inputs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from adventure_studio.scumm_link_bundle import LINK_BUNDLE_NAME, MANIFEST
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import compose_story_project
from test_scumm_toolchain import fake_upstream

STORY = Path(__file__).parents[1] / "examples" / "mini_story.json"


class LinkBundleTest(TestCase):
    def test_exact_inputs_output_hashes_and_legacy_archive_are_preserved(self):
        story = STORY.read_text()
        project = compose_story_project(story)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_upstream(root / "scummc")
            commands = []

            def runner(args, **kwargs):
                output = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    commands.append(args)
                    output.with_suffix(".000").write_bytes(b"index")
                    output.with_suffix(".001").write_bytes(b"data")
                else:
                    output.write_bytes(output.name.encode())

            def build(name, include):
                return export_native_project(project, root / "scummc", root / (name + ".zip"), runner,
                                             story_raw=story, write_room_names=True, write_linker_bundle=include)

            normal = build("normal", False)
            first = build("test-a", True)
            second = build("test-b", True)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(normal) as baseline, ZipFile(first) as enhanced:
                self.assertEqual(set(enhanced.namelist()), set(baseline.namelist()) | {LINK_BUNDLE_NAME})
                for name in baseline.namelist():
                    self.assertEqual(enhanced.read(name), baseline.read(name), name)
                with ZipFile(BytesIO(enhanced.read(LINK_BUNDLE_NAME))) as portable:
                    raw = portable.read(MANIFEST)
                    manifest = json.loads(raw)
                    self.assertNotIn(str(root).encode(), raw)
                    objects = [entry["file"] for entry in manifest["inputs"]]
                    self.assertEqual(objects, ["objekte/" + Path(name).name
                                               for name in commands[1][1:] if name.endswith(".roobj")])
                    self.assertEqual(set(portable.namelist()), {*objects, MANIFEST, "README.txt"})
                    options = commands[1][3:3 + len(manifest["arguments"]) - 2 - len(objects)]
                    self.assertEqual(manifest["arguments"], ["-o", "tentacle", *options, *objects])
                    self.assertIn("-write-room-names", options)
                    self.assertEqual(manifest["linker_sha256"], sha256((root / "scummc/sld").read_bytes()).hexdigest())
                    for entry in manifest["inputs"]:
                        reproduced = portable.read(entry["file"])
                        self.assertEqual(reproduced, Path(entry["file"]).name.encode())
                        self.assertEqual(sha256(reproduced).hexdigest(), entry["sha256"])
                    for name, digest in manifest["output_sha256"].items():
                        self.assertEqual(sha256(enhanced.read(name)).hexdigest(), digest)
