"""Preserve the tool's cause without publishing an incomplete game."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import compose_story_project
from test_scumm_toolchain import fake_upstream

SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story.json").read_text()


class StudioCompilerErrorTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.upstream = self.root / "scummc"
        self.zip = self.root / "adventure.zip"
        fake_upstream(self.upstream)
        self.raw = compose_story_project(SAMPLE)

    def test_real_runner_retains_compiler_file_line_and_cause(self):
        fake = self.upstream / "scc"
        fake.write_text(
            "#!/bin/sh\n"
            "for arg do last=$arg; done\n"
            "printf '%s:55: UnknownResource is not a declared resource.\\n' \"$last\" >&2\n"
            "exit 2\n")
        fake.chmod(0o755)
        with self.assertRaisesRegex(RuntimeError, r"scc: build/resources/.*\.scc:55: UnknownResource") as result:
            export_native_project(self.raw, self.upstream, self.zip, story_raw=SAMPLE)
        self.assertNotIn("/tmp/adventure-studio-native-", str(result.exception))
        self.assertFalse(self.zip.exists())

    def test_linker_error_also_names_the_tool_and_preserves_no_output(self):
        def runner(args, **kwargs):
            if Path(args[0]).name == "sld":
                raise subprocess.CalledProcessError(2, args, stderr=b"Unresolved symbol StudyDoor\n")
            self.assertNotIn("stderr", kwargs)
            target = Path(args[args.index("-o") + 1])
            target.write_bytes(b"fixture")
        with self.assertRaisesRegex(RuntimeError, "sld: Unresolved symbol StudyDoor"):
            export_native_project(self.raw, self.upstream, self.zip, story_raw=SAMPLE, runner=runner)
        self.assertFalse(self.zip.exists())

    def test_empty_stderr_does_not_invent_a_cause(self):
        def runner(args, **kwargs):
            raise subprocess.CalledProcessError(2, args, stderr=b"")
        with self.assertRaises(subprocess.CalledProcessError):
            export_native_project(self.raw, self.upstream, self.zip, story_raw=SAMPLE, runner=runner)
        self.assertFalse(self.zip.exists())
