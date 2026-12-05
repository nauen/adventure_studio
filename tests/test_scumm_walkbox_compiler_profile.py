from pathlib import Path
import subprocess
import unittest

from adventure_studio.scumm_walkbox_compiler_profile import (
    verify_geometric_walkbox_compiler,
)


def chunk(tag, data):
    return tag + (len(data)+8).to_bytes(4, "big") + data


def obj(code, version=6):
    return chunk(b"room", bytes((version,)) +
                 chunk(b"lscr", b"\0\0" + chunk(b"scob", code)))


class WalkboxCompilerProfileTest(unittest.TestCase):
    def test_verifies_fresh_dedicated_script(self):
        for code in (b"\x00\x03\x00\xf1\xaf", b"\x01\x03\0\x01\xf1\0\xaf"):
            with self.subTest(code=code):
                work = None
                def run(argv, **kwargs):
                    nonlocal work
                    source = Path(argv[-1])
                    work = source.parent
                    self.assertIn("isActorInBox(3,241)", source.read_text())
                    self.assertEqual(argv[1:3], ["-V", "6"])
                    self.assertTrue(kwargs["check"])
                    self.assertTrue(kwargs["capture_output"])
                    Path(argv[argv.index("-o")+1]).write_bytes(obj(code))
                verify_geometric_walkbox_compiler(Path("/external/scc"), run)
                self.assertFalse(work.exists())

    def test_wrong_version_truncated_wrong_arity_or_hidden_opcode(self):
        for output in (None, obj(b"\x00\x03\xaf"), obj(b"\x00\x03\x00\xf1\xaf", 7),
                       obj(b"\x00\x03\x00\xf1\xaf")[:-1],
                       chunk(b"room", b"\x06" + chunk(b"data", b"\x00\x03\x00\xf1\xaf"))):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, "Geometrische Laufbox"):
                def run(argv, **kwargs):
                    if output is not None:
                        Path(argv[argv.index("-o")+1]).write_bytes(output)
                verify_geometric_walkbox_compiler(Path("/external/scc"), run)

    def test_distinguishes_wrong_arity_from_setup_failure(self):
        for error, expected in (
            (subprocess.CalledProcessError(1, ["scc"], stderr="Function isActorInBox needs 1 args, 2 found."),
             "v6-Compilerprofil"),
            (OSError("bad interpreter"), "nicht gestartet"),
            (subprocess.TimeoutExpired(["scc"], 15), "nicht abgeschlossen"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex((ValueError, RuntimeError), expected):
                def run(*args, **kwargs):
                    raise error
                verify_geometric_walkbox_compiler(Path("/external/scc"), run)
