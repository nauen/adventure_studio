"""One real figure request, with native direction and gesture layout."""
import json
import unittest
from pathlib import Path
from adventure_studio.studio_figure_image_request import figure_image_request
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.story_document import canonical_story_json
from adventure_studio.scumm_project import canonical_json

class FigureRequestTest(unittest.TestCase):
    def test_exact_direction_rows_and_companion_reference(self):
        story_raw=Path(__import__("adventure_studio").__file__).with_name("starter_story.json").read_text()
        raw=canonical_json(compile_story_to_scumm(parse_story_document(story_raw)))
        walk=json.loads(figure_image_request(story_raw,raw,"EgoDesign",None,True,30,44,True,"Eine junge Kartografin","walk"))
        speech=json.loads(figure_image_request(story_raw,raw,"EgoDesign",None,True,30,44,True,"Eine junge Kartografin","speech"))
        assert walk["rows"]==speech["rows"]==["Ost / rechts","West / links","Süd / vorne","Nord / hinten"]
        assert len(walk["columns"])==4 and len(speech["columns"])==3
        assert walk["design"]==speech["design"]=="Eine junge Kartografin"
        assert "Laufbogen" in speech["reference_instruction"]
