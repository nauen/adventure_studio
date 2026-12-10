"""When ScummC rejects a room, the Studio author's error preserves why."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import compose_story_project
from test_scumm_toolchain import fake_upstream

SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story.json").read_text()


class StudioCompilerErrorTest(unittest.TestCase):
    def test_room_name_line_and_compiler_cause_are_visible_without_a_partial_zip(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            upstream = root / "scummc"
            fake_upstream(upstream)
            # Fake the compiler's ordinary stderr format, including its
            # temporary paths, without depending on an installed toolchain.
            fake = upstream / "scc"
            fake.write_text(
                "#!/bin/sh\n"
                "for arg do last=$arg; done\n"
                "printf '%s:55: UnknownResource is not a declared resource.\\n' \"$last\" >&2\n"
                "exit 2\n")
            fake.chmod(0o755)
            destination = root / "adventure.zip"
            with self.assertRaisesRegex(RuntimeError, r"\.scc:55: UnknownResource is not a declared resource") as result:
                export_native_project(compose_story_project(SAMPLE), upstream, destination, story_raw=SAMPLE)
            self.assertNotIn("/tmp/adventure-studio-native-", str(result.exception))
            self.assertFalse(destination.exists())
