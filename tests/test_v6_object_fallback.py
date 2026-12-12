"""One authored object response covers otherwise unhandled player actions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_choices
from examples.build_station import EXAMPLE, author_project


class ObjectFallbackTest(unittest.TestCase):
    def test_authored_fallback_roundtrips_as_a_distinct_object_entry(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        updated = append_sequence_step(raw, "Service", "StatusPanel", "ASUnhandledObjectAction",
                                       "Raummeldung anzeigen", None, None, None,
                                       None, 120, 45, subtitle="OTHER ACTION")
        _, reopened = parse_studio_project(canonical_studio_project(story, updated))
        self.assertIn(("Service / StatusPanel / Andere Objektaktionen [sonst/immer]",
                       "Service|StatusPanel|ASUnhandledObjectAction"), sequence_choices(reopened))
        document = parse_document(reopened)
        room = next(room for room in document.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              document.interaction_sequences,
                                              document.actors, document.costumes, room)
        panel = source.split("    object StatusPanel {\n", 1)[1].split("    object ", 1)[0]
        self.assertEqual(panel.count("case LookAt:"), 1)
        self.assertEqual(panel.count("case ASUnhandledObjectAction:"), 1)
        self.assertIn("OTHER ACTION", panel)
        self.assertNotIn("default:", panel)

    def test_dispatch_preserves_explicit_entries_and_bootstrap_callbacks(self):
        from adventure_studio.scumm_bootstrap import inject_object_fallback

        source = ("        if(getObjectVerbEntrypoint(objA,Preposition)) {\n"
                  "            startObject2(objA,Preposition,[ vrb, objA ]);\n"
                  "        }\n"
                  "        if(getObjectVerbEntrypoint(objA,vrb)) {\n"
                  "            startObject(2,objA,vrb,[ vrb, objA, objB ]);\n"
                  "            // if the verb locked the cursor wait until its unlocked\n"
                  "            do breakScript() until(cursorOn);\n"
                  "        } else {\n"
                  "            //otherwise use our default:\n"
                  "            defaultAction(vrb, act ? act : objA, objB);\n"
                  "        }\n")
        updated, header = inject_object_fallback(source, "original\n")
        self.assertIn("verb ASUnhandledObjectAction;", header)
        self.assertIn("startObject2(objA,Preposition,[ vrb, objA ]);", updated)
        self.assertIn("else if(vrb != WalkTo && vrb != PickUp", updated)
        self.assertLess(updated.index("startObject(2,objA,vrb"),
                        updated.index("startObject(2,objA,ASUnhandledObjectAction,[ vrb, objA, objB ]);"))
        self.assertLess(updated.index("startObject(2,objA,ASUnhandledObjectAction"),
                        updated.index("defaultAction(vrb"))
