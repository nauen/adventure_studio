"""One logical action may use a bitmap slot without losing its spoken caption."""
import unittest

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_verb_presentation import (
    VerbIconBinding, VerbPresentationStep, emit_verb_presentation, install_verb_graphics,
)


BOOTSTRAP = """int sntcVerb,sntcObjA,sntcObjB;
        sntcVerb = WalkTo;
        setVerbName("%v{sntcVerb} %n{sntcObjA}");
        setCurrentVerb(Open);
        initVerb();
        setVerbName("Open");
        setVerbKey('o');
        setCurrentVerb(Use);
        initVerb();
        setVerbName("Use");
        setVerbKey('u');
                sntcVerb = vrb;
            doSentence(sntcVerb,sntcObjA,0,sntcObjB);
"""
HEADER = "verb Open, Use;\n"


class VerbGraphicsRoutingTest(unittest.TestCase):
    def test_existing_text_exports_unchanged(self):
        self.assertEqual(install_verb_graphics(BOOTSTRAP, HEADER, {}), (BOOTSTRAP, HEADER))
        self.assertEqual(emit_verb_presentation(VerbPresentationStep("Open", "Scan"), ""),
                         'setCurrentVerb(Open);\nsetVerbName("Scan");\nredrawVerb();\n')

    def test_two_graphics_keep_two_independent_captions_and_action_ids(self):
        body, header = install_verb_graphics(BOOTSTRAP, HEADER, {"Use": "ASUse", "Open": "ASOpen"})
        for verb, key in (("Open", "o"), ("Use", "u")):
            self.assertIn(f"verb ASCaption{verb};", header)
            self.assertIn(f"setCurrentVerb(ASCaption{verb});\n        initVerb();\n"
                          f'        setVerbName("{verb}");\n        setVerbOff();', body)
            self.assertIn(f"setCurrentVerb({verb});\n        initVerb();\n"
                          f"        setVerbObject(AS{verb},ResRoom);\n        setVerbKey('{key}');", body)
            self.assertIn(f"if(vrb == {verb}) ASCaptionVerb = ASCaption{verb};", body)
        self.assertIn("%v{ASCaptionVerb} %n{sntcObjA}", body)
        self.assertIn("doSentence(sntcVerb,sntcObjA,0,sntcObjB);", body)
        self.assertEqual(body.count("ASCaptionVerb = vrb;"), 1)

    def test_runtime_label_change_keeps_bitmap_and_real_key_target(self):
        changed = VerbPresentationStep("Open", "Scan", 120)
        self.assertEqual(emit_verb_presentation(changed, "", graphic_verbs={"Open"}),
                         'setCurrentVerb(ASCaptionOpen);\nsetVerbName("Scan");\n'
                         'setCurrentVerb(Open);\nsetVerbKey(120);\nredrawVerb();\n')
        unchanged = VerbPresentationStep("Use", "Combine", 99)
        self.assertEqual(emit_verb_presentation(unchanged, "", graphic_verbs={"Open"}),
                         'setCurrentVerb(Use);\nsetVerbName("Combine");\nsetVerbKey(99);\nredrawVerb();\n')

    def test_unsupported_slot_or_resource_is_rejected(self):
        for mapping in ({"WalkTo": "ASWalk"}, {"Open": "not valid"}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                install_verb_graphics(BOOTSTRAP, HEADER, mapping)

    def test_same_inventory_asset_can_be_used_by_two_actions(self):
        body, header = install_verb_graphics(BOOTSTRAP, HEADER, {"Open": "RelayIcon", "Use": "RelayIcon"})
        self.assertEqual(body.count("setVerbObject(RelayIcon,ResRoom);"), 2)
        self.assertIn("ASCaptionOpen", header)
        self.assertIn("ASCaptionUse", header)

    def test_existing_project_can_store_two_bindings_and_clear_them(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(raw)
        self.assertNotIn('"verb_icons"', canonical_json(doc))
        bindings = (VerbIconBinding("Open", "Relay"), VerbIconBinding("Use", "Relay"))
        edited = canonical_json(replace(doc, verb_icons=bindings))
        restored_story, restored = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(restored_story, story)
        self.assertEqual(parse_document(restored), replace(doc, verb_icons=bindings))
        self.assertEqual(canonical_json(replace(parse_document(restored), verb_icons=())), canonical_json(doc))
        for bad in ((VerbIconBinding("Open", "NoSuchItem"),), bindings[:1] * 2):
            with self.assertRaises(ValueError):
                parse_document(canonical_json(replace(doc, verb_icons=bad)))

    def test_unexpected_bootstrap_is_rejected_not_silently_modified(self):
        with self.assertRaises(ValueError):
            install_verb_graphics(BOOTSTRAP.replace('setVerbName("Open");', 'unexpected();'),
                                  HEADER, {"Open": "ASOpen"})


if __name__ == "__main__":
    unittest.main()
