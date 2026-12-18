"""Reject mismatching browser bytes before invoking the normal native replay."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from replay_st06_timeline import REQUIRED, exact_browser_input


class NativeTimelineInputTests(TestCase):
    def test_only_verified_archive_and_native_bytes_are_accepted(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "430.zip"
            with ZipFile(path, "w") as archive:
                for name in REQUIRED:
                    archive.writestr(name, name.encode())
            proof = {"archive_sha256": sha256(path.read_bytes()).hexdigest(),
                     "linked_sha256": {name: sha256(name.encode()).hexdigest() for name in REQUIRED[:2]}}
            self.assertEqual(exact_browser_input(path, proof)["project.json"], b"project.json")
            wrong = proof["linked_sha256"] | {"tentacle.001": "wrong"}
            with self.assertRaisesRegex(ValueError, "native bytes"):
                exact_browser_input(path, proof | {"linked_sha256": wrong})
            with self.assertRaisesRegex(ValueError, "archive differs"):
                exact_browser_input(path, proof | {"archive_sha256": "wrong"})
