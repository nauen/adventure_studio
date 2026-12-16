"""Contract for the classic inventory grid in saved and recompiled projects."""
import json
from pathlib import Path
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

LIGHTHOUSE = Path(__file__).resolve().parents[1] / 'examples' / 'lighthouse_story.json'


class StudioInventoryLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = canonical_studio_project(LIGHTHOUSE.read_text())
        cls.story, cls.native = parse_studio_project(cls.baseline)

    def test_layout_survives_reload_story_edit_and_regular_export_composition(self):
        project = json.loads(self.baseline)
        project['native']['inventory_layout'] = [2, 2]
        story, native = parse_studio_project(json.dumps(project))
        self.assertEqual(parse_document(native).inventory_layout, (2, 2))
        self.assertEqual(json.loads(canonical_studio_project(story, native))['native']['inventory_layout'], [2, 2])
        edited = json.loads(story)
        edited['story']['chapters'][0]['title'] += ' (bearbeitet)'
        exported = compose_story_project(json.dumps(edited), native)
        self.assertEqual(parse_document(exported).inventory_layout, (2, 2))
        self.assertEqual(parse_document(exported).rooms, parse_document(self.native).rooms)

    def test_default_is_elided_for_old_projects_and_when_reset(self):
        self.assertNotIn('inventory_layout', json.loads(self.baseline)['native'])
        self.assertEqual(parse_document(self.native).inventory_layout, (4, 2))
        project = json.loads(self.baseline)
        project['native']['inventory_layout'] = [4, 2]
        story, native = parse_studio_project(json.dumps(project))
        self.assertEqual(canonical_studio_project(story, native), self.baseline)

    def test_invalid_grid_never_loads_from_studio_or_native_json(self):
        for invalid in ([5, 1], [1, 3], [0, 1], [True, 1], [2], '2x2'):
            for data, reader in ((self.baseline, parse_studio_project), (self.native, parse_document)):
                with self.subTest(layout=invalid, reader=reader.__name__):
                    document = json.loads(data)
                    document.get('native', document)['inventory_layout'] = invalid
                    with self.assertRaisesRegex(ValueError, 'Inventarraster'):
                        reader(json.dumps(document))
