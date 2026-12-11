"""The ordinary Studio export can collect the pinned compiler's real inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_build_dependencies import compiler_dependencies


class CompilerDependencyTests(TestCase):
    def setUp(self):
        work = TemporaryDirectory(prefix="studio space ")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.project = self.root / "build" / "resources"
        self.runtime = self.root / "scummc"
        self.road = self.runtime / "examples" / "road"
        for folder in (self.project, self.road, self.runtime / "include"):
            folder.mkdir(parents=True)
        for path in (self.project / "Control.scc", self.project / "Control.bmp",
                     self.road / "common.scc", self.runtime / "include" / "scumm.h"):
            path.touch()

    def collect(self, report):
        def runner(args, *, check, cwd):
            self.assertTrue(check)
            self.assertEqual(cwd, self.root)
            self.assertEqual(args[1:4], ["-V", "6", "-d"])
            self.assertIn("scummc/examples/road", args)
            self.assertEqual(args[-1], "build/resources/Control.scc")
            (cwd / args[args.index("-o") + 1]).write_text(report)

        return compiler_dependencies(self.runtime / "scc", self.project / "Control.scc", self.project,
                                     self.project, self.runtime, self.road, runner)

    def test_scoped_report_is_deterministic_and_leaks_no_build_path(self):
        a = self.collect("Control.roobj: build/resources/Control.scc scummc/examples/road/common.scc "
                         "build/resources/Control.bmp scummc/include/scumm.h build/resources/Control.bmp\n")
        self.assertEqual(a, ("Projekt/Control.bmp", "Projekt/Control.scc",
                             "ScummC/examples/road/common.scc", "ScummC/include/scumm.h"))
        self.assertNotIn(str(self.root), "".join(a))

    def test_rejects_mismatched_target_missing_files_and_out_of_scope_paths(self):
        external = self.root / "outside.txt"
        external.touch()
        for report in ("Foo.roobj: build/resources/Control.bmp\n",
                       "Control.roobj: build/resources/Unknown.bmp\n",
                       "Control.roobj: outside.txt\n"):
            with self.subTest(report=report), self.assertRaises(ValueError):
                self.collect(report)
