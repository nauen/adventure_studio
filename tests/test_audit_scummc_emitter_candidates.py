from pathlib import Path
import tempfile
import unittest

from scripts.audit_scummc_emitter_candidates import compile_candidates


class ScummCEmitterCandidatesTest(unittest.TestCase):
    def test_known_calls_are_seeds_not_coverage(self):
        scope = {"builtin_tables": {"scc_func_v6_v7": [{"name": "walkActorTo"}],
                                    "scc_func_v6_only": [{"name": "shutdown"}],
                                    "scc_func_v7_only": [{"name": "startVideo"}]}}
        evidence = {"eintraege": {"builtin:shutdown": {"status": "Teilbelegt"}}}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            p = root/"exporter.py"
            p.write_text("""def assemble(actor):
    \"\"\"Docstring shutdown() is not emitted.\"\"\"
    # shutdown()
    emit(f"walkActorTo({actor}, 2, 4);")
    emit("my_walkActorTo(3); startVideo(1);")
    emit("  shutdown();")
""")
            matrix = compile_candidates(root, scope, evidence, ("exporter.py",))
        self.assertEqual(list(matrix), ["shutdown", "walkActorTo"])
        self.assertEqual(matrix["walkActorTo"]["crosswalk_status"], "Nicht geprüft")
        self.assertEqual(matrix["shutdown"]["crosswalk_status"], "Teilbelegt")
        self.assertEqual(matrix["shutdown"]["sites"], [
            {"file": "exporter.py", "line": 6, "scope": "assemble"}])
        self.assertEqual(matrix["walkActorTo"]["sites"], [
            {"file": "exporter.py", "line": 4, "scope": "assemble"}])

    def test_a_missing_module_is_not_silently_excluded(self):
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaises(FileNotFoundError):
                compile_candidates(Path(work), {"builtin_tables": {"scc_func_v6_v7": [],
                                   "scc_func_v6_only": []}}, {"eintraege": {}}, ("missing.py",))
