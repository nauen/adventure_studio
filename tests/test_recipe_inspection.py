from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase

from adventure_studio.scumm_assets import room_combination_bindings, scummc_room_source
from adventure_studio.scumm_recipe_inspection import recipe_choices, recipe_instrumentation, recipe_watches
from adventure_studio.scumm_native_inspection import NativeInspectionPoint
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_lighthouse import EXAMPLE, author_project


class RecipeInspectionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.document = parse_document(raw)
        cls.recipe = next(value for _, value in recipe_choices(cls.document) if value.endswith("::RepairedFuse"))

    def test_selected_recipe_watches_ownership_at_actual_changes(self):
        for pause in ("before", "after"):
            watches = recipe_watches(self.document, self.recipe, "lighthouset1", pause=pause)
            mapped = recipe_instrumentation(self.document, watches)
            self.assertTrue(mapped)
            for room in self.document.rooms:
                args = dict(combination_bindings=room_combination_bindings(room.name, self.document.rooms))
                ordinary = scummc_room_source(room, **args)
                diagnostic = scummc_room_source(room, **args, recipe_probe=mapped.get(room.name))
                self.assertNotIn("AS-DIAG", ordinary)
                if room.name not in mapped:
                    self.assertEqual(diagnostic, ordinary)
                    continue
                index, resolved, _ = mapped[room.name]
                recipe = diagnostic.split(f"script combine_{index}() {{", 1)[1].split("\n    }", 1)[0]
                offsets = [recipe.index(f"AS-DIAG {w.marker} {phase}")
                           for phase in ("before", "after") for w in resolved.points]
                self.assertEqual(offsets, sorted(offsets))
                self.assertLess(offsets[2], recipe.index("setObjectOwner("))
                self.assertLess(recipe.index("pickupObject("), offsets[3])
                self.assertEqual(recipe.count("sysPrint("), 1)
                self.assertEqual(recipe.count("== VAR_EGO"), 6)
                self.assertEqual(diagnostic.count("AS-DIAG"), 6)
                self.assertEqual(watches.points[-1].display_value(1), "ja")

    def test_stale_recipe_cannot_make_diagnostic(self):
        with self.assertRaisesRegex(ValueError, "vorhandene Inventarkombination"):
            recipe_watches(self.document, "recipe|removed", "lighthouset1", pause="before")

    def test_one_recipe_maps_to_both_ingredient_rooms_without_changing_marker_ids(self):
        workshop = next(r for r in self.document.rooms if r.name == "Workshop")
        harbor = next(r for r in self.document.rooms if r.name == "Harbor")
        rule = next(r for r in workshop.combine_rules if r.result_id == "RepairedFuse")
        item = next(h for h in workshop.hotspots if h.id == "Wire")
        changed_workshop = replace(workshop, combine_rules=(replace(rule, first_id="Harbor::Wire"),),
                                   hotspots=tuple(h for h in workshop.hotspots if h.id != "Wire"))
        changed_harbor = replace(harbor, hotspots=(*harbor.hotspots, item))
        doc = replace(self.document, rooms=tuple(
            changed_workshop if r is workshop else changed_harbor if r is harbor else r
            for r in self.document.rooms))
        _, choice = next(pair for pair in recipe_choices(doc) if pair[1].endswith("::RepairedFuse"))
        watches = recipe_watches(doc, choice, "lighthouset1", pause="after")
        bound = recipe_instrumentation(doc, watches)
        self.assertEqual(set(bound), {"Harbor", "Workshop"})
        markers = tuple(w.marker for w in watches.points)
        for room, (_, local, _) in bound.items():
            self.assertEqual(tuple(w.marker for w in local.points), markers)
            self.assertEqual(local.points[0].expression(), "(getObjectOwner(" +
                             ("Wire" if room == "Harbor" else "Harbor::Wire") + ") == VAR_EGO)")
        with self.assertRaisesRegex(ValueError, "gemeinsam messen"):
            recipe_instrumentation(doc, NativeInspectionPoint(choice, "AnyValue", "lighthouset1"))
