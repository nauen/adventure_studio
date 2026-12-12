"""Preserve an action's optional translation key without changing its identity."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from examples.build_station import EXAMPLE, author_project


class LocalizedActionLabelBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_existing_unbound_document_does_not_gain_a_translation_key(self):
        raw, _ = save_custom_verb(self.raw, None, "Scan", 60, 192, ord("z"))
        self.assertNotIn("catalog_key", json.loads(raw)["custom_verbs"][0])

    def test_language_key_roundtrip_retention_and_explicit_clear(self):
        raw, identifier = save_custom_verb(self.raw, None, "Scan", 60, 192, ord("z"),
                                          catalog_key="action.scan")
        raw = append_sequence_step(raw, "Service", "StatusPanel", identifier,
                                   "Raummeldung anzeigen", None, None, None, None,
                                   120, 45, subtitle="SCANNING")
        raw, same = save_custom_verb(raw, identifier, "Scan", 65, 192, ord("z"), centered=True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        self.assertEqual(same, identifier)
        self.assertEqual((doc.custom_verbs[0].catalog_key, doc.custom_verbs[0].key), ("action.scan", ord("z")))
        self.assertEqual(json.loads(reopened)["custom_verbs"][0]["catalog_key"], "action.scan")
        self.assertTrue(any(s.verb == identifier for s in doc.interaction_sequences))
        cleared, _ = save_custom_verb(reopened, identifier, "Scan", 65, 192, ord("z"), catalog_key=None)
        self.assertNotIn("catalog_key", json.loads(cleared)["custom_verbs"][0])
        self.assertIsNone(parse_document(cleared).custom_verbs[0].catalog_key)

    def test_invalid_key_cannot_be_stored(self):
        for bad in ("", "Bad key", "action/scan", 42):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Textschlüssel"):
                save_custom_verb(self.raw, None, "Scan", 60, 192, catalog_key=bad)
