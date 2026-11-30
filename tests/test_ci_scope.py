"""The PR gate must never silently omit an unknown or shared dependency."""
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
CI = runpy.run_path(str(ROOT / ".github/scripts/ci_scope.py"))


class CIScopeTests(unittest.TestCase):
    def test_docs_only(self):
        scope = CI["select_scope"](["docs/PROJECT_STATUS.md", "README.md"])
        self.assertEqual(scope, {"native": [], "studio": [], **dict.fromkeys(CI["EXTRA"], False)})

    def test_browser_groups_union_and_smoke(self):
        scope = CI["select_scope"](["tests/gradio_browser_boxm.py", "tests/gradio_browser_dialogue.py"])
        self.assertEqual(scope["native"], ["story"])
        self.assertEqual(scope["studio"], ["routing", "dialogue"])

    def test_ui_boundary(self):
        scope = CI["select_scope"](["src/adventure_studio/studio_gradio.py"])
        self.assertEqual(scope["studio"], CI["STUDIO"])
        self.assertEqual(scope["native"], ["story"])
        self.assertTrue(scope["inventory"])
        self.assertTrue(scope["dialogue"])

    def test_unknown_shared_and_empty_fail_closed(self):
        for paths in ([], ["src/adventure_studio/scumm_assets.py"], ["src/adventure_studio/new.py"],
                      [".github/workflows/native-validation.yml"], ["docs/new.py"],
                      ["tests/gradio_browser_boxm.py", "src/adventure_studio/studio_sequences.py"]):
            with self.subTest(paths=paths):
                self.assertEqual(CI["select_scope"](paths), CI["full_scope"]())

    def test_matrix_defaults_match_selector(self):
        for filename, key in (("scummc-experiment.yml", "NATIVE"), ("studio.yml", "STUDIO")):
            workflow = (ROOT / ".github/workflows" / filename).read_text(encoding="utf-8")
            self.assertIn("default: '" + json.dumps(CI[key], separators=(",", ":")) + "'", workflow)
            for shard in CI[key]:
                self.assertIn("matrix.shard == '" + shard + "'", workflow)
