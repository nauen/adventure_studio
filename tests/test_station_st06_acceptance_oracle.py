"""The future ST06 proof must not accept unrelated project edits or stale exports."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import DelayStep, PanCameraStep, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from station_st06_timeline_oracle import TARGET, compare_linked_export, compare_projects


class StationAcceptanceOracleTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.before = self.directory / "before.studio.json"
        self.after = self.directory / "after.studio.json"
        self.reopened = self.directory / "reopened.studio.json"
        self.before.write_text(author_project(EXAMPLE.read_text(), self.directory))
        self.story, raw = parse_studio_project(self.before.read_text())
        self.base = parse_document(raw)
        substitutions = {PanCameraStep(480): PanCameraStep(472), DelayStep(6): DelayStep(9)}
        self.edited = replace(self.base, interaction_sequences=tuple(
            replace(sequence, steps=tuple(substitutions.get(step, step) for step in sequence.steps))
            if (sequence.room, sequence.hotspot_id, sequence.verb) == TARGET else sequence
            for sequence in self.base.interaction_sequences
        ))
        self.after.write_text(self.encode(self.edited))
        self.reopened.write_bytes(self.after.read_bytes())

    def encode(self, document):
        return canonical_studio_project(self.story, canonical_json(document))

    def test_only_the_two_explicit_edits_pass(self):
        compare_projects(self.before, self.after, self.reopened)
        changed = replace(self.edited, interaction_sequences=tuple(
            replace(sequence, skippable=False)
            if (sequence.room, sequence.hotspot_id, sequence.verb) == TARGET else sequence
            for sequence in self.edited.interaction_sequences
        ))
        self.after.write_text(self.encode(changed))
        self.reopened.write_bytes(self.after.read_bytes())
        with self.assertRaisesRegex(AssertionError, "skip contract"):
            compare_projects(self.before, self.after, self.reopened)

    def test_reopened_file_browser_export_and_played_game_must_match(self):
        linked, browser, native = (self.directory / name for name in ("game.zip", "browser.json", "native.json"))
        # Deliberately fake file bytes: only the hash-joining code is under test here.
        data = {"tentacle.000": b"index", "tentacle.001": b"resources"}

        def export(document):
            with ZipFile(linked, "w") as bundle:
                bundle.writestr("story.json", self.story)
                bundle.writestr("project.json", canonical_json(document))
                for name, blob in data.items():
                    bundle.writestr(name, blob)

        hashes = {name: sha256(data[name]).hexdigest() for name in data}
        browser.write_text(json.dumps({"passed": True, "linked_sha256": hashes,
                                       "reopened_sha256": sha256(self.reopened.read_bytes()).hexdigest()}))
        native.write_text(json.dumps({"passed": True, "linked_sha256": hashes}))
        export(self.edited)
        compare_linked_export(self.reopened, linked, browser, native)
        export(self.base)
        with self.assertRaisesRegex(AssertionError, "not exported"):
            compare_linked_export(self.reopened, linked, browser, native)
        export(self.edited)
        native.write_text(json.dumps({"passed": True, "linked_sha256": {"tentacle.000": "previous run"}}))
        with self.assertRaisesRegex(AssertionError, "not the same exported game"):
            compare_linked_export(self.reopened, linked, browser, native)
