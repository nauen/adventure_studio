"""Contract checks use synthetic ZIP bytes for verifier unit tests, never as play evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from check_station_timeline_contract import EDITS, _evacuation, check_browser_exports
from examples.build_station import EXAMPLE, author_project


class TimelineEvidenceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.work = Path(scratch.name)
        cls.original = author_project(EXAMPLE.read_text(), cls.work / "assets")
        cls.story, native = parse_studio_project(cls.original)
        edited = json.loads(native)
        steps = _evacuation(edited)["steps"]
        for old, field, value in EDITS:
            next(step for step in steps if step == old)[field] = value
        cls.new = canonical_studio_project(cls.story, json.dumps(edited))
        cls.baseline = cls.work / "start.studio.json"
        cls.baseline.write_text(cls.original)

    def verify(self, *, mismatch=False, foreign_story=False, lost_edit=False):
        reopened = self.work / "saved.studio.json"
        reopened.write_text(self.original if lost_edit else self.new)
        desktop, mobile = self.work / "1440.zip", self.work / "430.zip"
        _, native = parse_studio_project(reopened.read_text())
        with ZipFile(desktop, "w") as archive:
            archive.writestr("story.json", "{}" if foreign_story else self.story)
            archive.writestr("project.json", native)
            archive.writestr("tentacle.000", b"fixture-directory")
            archive.writestr("tentacle.001", b"fixture-resources")
        mobile.write_bytes(desktop.read_bytes() + (b"\x00" if mismatch else b""))
        return check_browser_exports(self.baseline, reopened, desktop, mobile)

    def test_exact_export_provides_native_handoff_hashes(self):
        result = self.verify()
        self.assertEqual(len(result["archive_sha256"]), 64)
        self.assertEqual(set(result["linked_sha256"]), {"tentacle.000", "tentacle.001"})

    def test_bytes_must_match_between_viewports_even_if_manifest_would_match(self):
        with self.assertRaisesRegex(AssertionError, "different ZIP bytes"):
            self.verify(mismatch=True)

    def test_linked_story_drift_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Linked Story differs"):
            self.verify(foreign_story=True)

    def test_missing_timeline_edit_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "lost a timeline edit"):
            self.verify(lost_edit=True)


if __name__ == "__main__":
    unittest.main()
