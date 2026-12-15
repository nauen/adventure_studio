from pathlib import Path
from unittest import TestCase

from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_service import add_named_inventory_recipe, add_room_item


class NamedRecipeAuthoringTests(TestCase):
    def test_create_and_reuse_a_named_result_without_internal_ids(self):
        raw = Path("examples/lighthouse_story.json").read_text()
        raw = add_room_item(raw, "Workshop", "ScrapMetal", "Metallstück", "Ein Rest Metall.", "pickup").story_json
        raw = add_room_item(raw, "Workshop", "SpareSolder", "Lötzinn", "Ein Stück Lötzinn.", "pickup").story_json
        new = add_named_inventory_recipe(raw, "Metallblech hergestellt.", "ScrapMetal", "SpareSolder",
                                        None, "Metallblech", "Ein Blech.", "Workshop")
        story = parse_story_document(new.story_json)
        recipe = next(r for r in story.recipes if r.title == "Metallblech hergestellt.")
        alternate = add_named_inventory_recipe(new.story_json, "Anderer Weg.", "Wire", "ScrapMetal",
                                              recipe.result_item_id, "ignored", "ignored", "Harbor")
        after = parse_story_document(alternate.story_json)
        self.assertEqual(after.items, story.items)
        self.assertEqual(after.recipes[-1].result_item_id, recipe.result_item_id)
        self.assertNotEqual(after.recipes[-1].id, recipe.id)
        self.assertEqual(after.recipes[-1].ingredients, ("Wire", "ScrapMetal"))
