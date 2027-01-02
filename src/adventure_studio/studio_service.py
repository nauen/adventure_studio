"""UI-independent story editing facade; all changes use the existing validator.

The GUI and future MCP adapter share these functions. No generated runtime
scripts, persistence side-effects or AI-generated source code live here.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .story import Character, Dialogue, DialogueNode, DialogueChoice, Item, Placement, Puzzle, Recipe, Story, verify_story
from .story_changes import PutEntity, StoryChangeReport, edit_story
from .story_document import canonical_story_json, parse_story_document
from .story_to_scumm import compile_story_to_scumm
from .export_compatibility import ExportCompatibility, assess_export, format_export_warning
from .studio_preview import authoring_scene_preview, preview_positions
from .story_localization import story_authoring_template_json, validate_story_catalog
from .localization import canonical_catalog_json, charset_plan, parse_catalog


def export_warning(story: Story) -> str:
    """Report adapter limitations without rejecting valid authoring edits.

    The exporter itself still rejects unsupported stories; no content is
    silently omitted from a generated SCUMM game.
    """
    return format_export_warning(assess_export(story))


def assess_story_export(raw: str) -> ExportCompatibility:
    """Machine-readable target-specific blockers for Studio or future clients."""
    return assess_export(parse_story_document(raw))


@dataclass(frozen=True)
class StudioView:
    chapters: tuple[tuple[str, str], ...]
    scenes: tuple[tuple[str, str], ...]
    items: tuple[tuple[str, str, str], ...]
    puzzles: tuple[tuple[str, str], ...]
    playable_path: tuple[str, ...]


@dataclass(frozen=True)
class StudioEdit:
    story_json: str
    report: StoryChangeReport


@dataclass(frozen=True)
class StudioProposal:
    base_json: str
    edit: StudioEdit


def describe_story(raw: str) -> StudioView:
    story = parse_story_document(raw)
    return StudioView(
        chapters=tuple((chapter.id, chapter.title) for chapter in story.chapters),
        scenes=tuple((scene.id, scene.title) for scene in story.scenes),
        items=tuple((item.id, item.name, item.scene_id) for item in story.items),
        puzzles=tuple((puzzle.id, puzzle.title) for puzzle in story.puzzles),
        playable_path=verify_story(story),
    )


def _commit(story: Story, operation: PutEntity) -> StudioEdit:
    return _commit_many(story, (operation,))


def _commit_many(story: Story, operations: tuple[PutEntity, ...], *, final_puzzle_id: str | None = None) -> StudioEdit:
    changed, report = edit_story(story, operations, final_puzzle_id=final_puzzle_id)
    # Export support is a separate capability; authoring validity is checked
    # by edit_story and the strict JSON roundtrip below.
    warning = export_warning(changed)
    # UI output is again parsed by the same strict format boundary.
    canonical = canonical_story_json(changed)
    parse_story_document(canonical)
    return StudioEdit(canonical, replace(report, export_warning=warning))


def change_scene(raw: str, scene_id: str, title: str, description: str) -> StudioEdit:
    story = parse_story_document(raw)
    scene = next((scene for scene in story.scenes if scene.id == scene_id), None)
    if scene is None:
        raise ValueError("Unknown scene ID")
    if not title.strip() or not description.strip():
        raise ValueError("Scene title and description cannot be empty")
    return _commit(story, PutEntity("scene", replace(scene, title=title.strip(),
                                                     description=description.strip())))


def change_item(raw: str, item_id: str, name: str, description: str) -> StudioEdit:
    story = parse_story_document(raw)
    item = next((item for item in story.items if item.id == item_id), None)
    if item is None:
        raise ValueError("Unknown item ID")
    if not name.strip() or not description.strip():
        raise ValueError("Item name and description cannot be empty")
    return _commit(story, PutEntity("item", replace(item, name=name.strip(),
                                                   description=description.strip())))


def change_item_giver(raw: str, item_id: str, giver_id: str | None,
                      choice_id: str | None = None) -> StudioEdit:
    story = parse_story_document(raw)
    item = next((item for item in story.items if item.id == item_id), None)
    if item is None or item.role != "pickup":
        raise ValueError("Dialogue giver requires an inventory pickup")
    if giver_id and giver_id.startswith("puzzle:"):
        if choice_id:
            raise ValueError("Eine Rätselbelohnung benötigt keine Dialogantwort.")
        return _commit(story, PutEntity("item", replace(item, given_by=None, given_on_choice=None,
                                                           given_by_puzzle=giver_id.removeprefix("puzzle:"))))
    return _commit(story, PutEntity("item", replace(item, given_by=giver_id or None,
                                                       given_on_choice=choice_id or None,
                                                       given_by_puzzle=None)))


def add_puzzle_reward(raw: str, puzzle_id: str, item_id: str,
                      name: str, description: str) -> StudioEdit:
    """Create a portable, initially unavailable inventory reward as one reviewed edit."""
    story = parse_story_document(raw)
    puzzle = next((p for p in story.puzzles if p.id == puzzle_id), None)
    if puzzle is None or not puzzle.requires:
        raise ValueError("Bitte ein vorhandenes Inventarrätsel als Quelle wählen.")
    if (not item_id or not item_id.isascii() or not item_id.isidentifier()
            or not item_id[0].isalpha() or any(i.id.lower()==item_id.lower() for i in story.items)):
        raise ValueError("Bitte eine neue gültige Gegenstands-ID angeben.")
    if not name.strip() or not description.strip():
        raise ValueError("Name und Beschreibung der Belohnung sind erforderlich.")
    return _commit(story, PutEntity("item", Item(item_id, name.strip(), description.strip(),
                        puzzle.scene_id, "pickup", keep_unreferenced=True, given_by_puzzle=puzzle_id)))


def add_decoration(raw: str, scene_id: str, item_id: str,
                   name: str, description: str) -> StudioEdit:
    return add_room_item(raw, scene_id, item_id, name, description, "decoration")


def add_room_item(raw: str, scene_id: str, item_id: str, name: str,
                  description: str, role: str) -> StudioEdit:
    if role not in ("decoration", "pickup"):
        raise ValueError("Choose decoration or pickup")
    story = parse_story_document(raw)
    if scene_id not in {scene.id for scene in story.scenes}:
        raise ValueError("Unknown scene ID")
    if not item_id.isascii() or not item_id.isidentifier() or not item_id[0].isalpha():
        raise ValueError("Object ID must start with a letter and contain only ASCII letters, digits or _")
    if any(item.id == item_id for item in story.items):
        raise ValueError("Object ID already exists")
    if not name.strip() or not description.strip():
        raise ValueError("Object name and description cannot be empty")
    item = Item(item_id, name.strip(), description.strip(), scene_id, role,
                keep_unreferenced=role == "pickup")
    return _commit(story, PutEntity("item", item))


def add_inventory_recipe(raw: str, recipe_id: str, title: str, first_id: str, second_id: str,
                         result_id: str, result_name: str, result_description: str,
                         result_scene_id: str | None = None) -> StudioEdit:
    """Create a recipe and, if needed, its hidden result in one proposal."""
    story = parse_story_document(raw)
    items = {i.id: i for i in story.items}
    for id_ in (recipe_id, result_id):
        if not id_.isascii() or not id_.isidentifier() or not id_[0].isalpha():
            raise ValueError("Recipe and result need valid stable IDs")
    if any(r.id == recipe_id for r in story.recipes):
        raise ValueError("Recipe ID already exists")
    if first_id not in items or second_id not in items or first_id == second_id:
        raise ValueError("Choose two distinct existing inventory ingredients")
    first, second = items[first_id], items[second_id]
    if first.role not in ("pickup", "crafted") or second.role not in ("pickup", "crafted"):
        raise ValueError("Recipe ingredients must be inventory objects")
    if not title.strip():
        raise ValueError("Recipe title is required")
    recipe = Recipe(recipe_id, title.strip(), (first_id, second_id), result_id)
    if result_id in items:
        result = items[result_id]
        if result.role != "crafted":
            raise ValueError("Existing recipe result must be a crafted item")
        if ((result_name.strip() and result_name.strip() != result.name)
                or (result_description.strip() and result_description.strip() != result.description)
                or (result_scene_id and result_scene_id != result.scene_id)):
            raise ValueError("Existing result metadata cannot be changed by adding a recipe")
        return _commit(story, PutEntity("recipe", recipe))
    if result_scene_id is None:
        result_scene_id = first.scene_id  # Preserve the existing authoring API default.
    if result_scene_id not in {scene.id for scene in story.scenes}:
        raise ValueError("Unknown recipe result room")
    if not all(text.strip() for text in (result_name, result_description)):
        raise ValueError("New result name and description are required")
    result = Item(result_id, result_name.strip(), result_description.strip(), result_scene_id,
                  "crafted", keep_unreferenced=True)
    return _commit_many(story, (PutEntity("item", result), PutEntity("recipe", recipe)))


def add_named_inventory_recipe(raw: str, title: str, first_id: str | None, second_id: str | None,
                               result_id: str | None, name: str, description: str,
                               scene_id: str | None) -> StudioEdit:
    """Supply stable internal IDs for the ordinary recipe editor."""
    from itertools import count

    story = parse_story_document(raw)

    def fresh(prefix, entities):
        used = {entity.id.lower() for entity in entities}
        return next(key for i in count(1) if (key := f"{prefix}{i}").lower() not in used)

    recipe_id = fresh("Recipe", story.recipes)
    if result_id:
        if result_id not in {item.id for item in story.items if item.role == "crafted"}:
            raise ValueError("Ein vorhandenes herstellbares Ergebnis wählen.")
        return add_inventory_recipe(raw, recipe_id, title, first_id, second_id, result_id, "", "", None)
    if not name.strip() or not description.strip():
        raise ValueError("Name und Beschreibung für das neue Ergebnis eintragen.")
    return add_inventory_recipe(raw, recipe_id, title, first_id, second_id,
                                fresh("CraftedItem", story.items), name, description, scene_id)


def change_inventory_recipe(raw: str, recipe_id: str, title: str,
                            first_id: str, second_id: str) -> StudioEdit:
    """Edit a recipe without replacing its result item or stable identity."""
    story = parse_story_document(raw)
    recipe = next((r for r in story.recipes if r.id == recipe_id), None)
    if recipe is None:
        raise ValueError("Unknown recipe ID")
    items = {item.id: item for item in story.items}
    if not title.strip():
        raise ValueError("Recipe title is required")
    if (first_id == second_id or recipe.result_item_id in (first_id, second_id)
            or first_id not in items or second_id not in items):
        raise ValueError("Choose two distinct existing inventory ingredients other than the result")
    if any(items[item_id].role not in ("pickup", "crafted")
           for item_id in (first_id, second_id)):
        raise ValueError("Recipe ingredients must be inventory objects")
    updated = replace(recipe, title=title.strip(), ingredients=(first_id, second_id))
    # Replacing an ingredient is not a request to delete its physical item,
    # placement or artwork. Keep it explicitly optional if its last reference
    # disappears; the normal story consolidation remains unchanged.
    referenced = {item for puzzle in story.puzzles for item in puzzle.requires}
    referenced.update(item for other in story.recipes if other.id != recipe.id
                      for item in other.ingredients)
    referenced.update(item for choice in story.dialogue_choices for item in choice.requires_inventory)
    referenced.update(updated.ingredients)
    keep = tuple(PutEntity("item", replace(items[item_id], keep_unreferenced=True))
                 for item_id in recipe.ingredients
                 if item_id not in referenced and not items[item_id].keep_unreferenced)
    return _commit_many(story, (PutEntity("recipe", updated), *keep))


def change_puzzle(raw: str, puzzle_id: str, title: str,
                  required_item_ids: tuple[str, ...], target_label: str | None = None,
                  target_description: str | None = None) -> StudioEdit:
    story = parse_story_document(raw)
    puzzle = next((puzzle for puzzle in story.puzzles if puzzle.id == puzzle_id), None)
    if puzzle is None:
        raise ValueError("Unknown puzzle ID")
    if not title.strip() or any(not item_id.strip() for item_id in required_item_ids):
        raise ValueError("Puzzle needs a title and valid item IDs")
    if not required_item_ids and puzzle.opens_scene_id is None:
        raise ValueError("Local inventory lock needs at least one required item")
    names = {}
    for field,value in (("target_label",target_label),("target_description",target_description)):
        if value is not None:
            if not isinstance(value,str):
                raise ValueError("Bitte einen Text für das Rätselobjekt eingeben.")
            names[field]=value.strip() or None
    updated = replace(puzzle, title=title.strip(), requires=required_item_ids, **names)
    referenced = {item for other in story.puzzles if other.id != puzzle_id for item in other.requires}
    referenced.update(item for recipe in story.recipes for item in recipe.ingredients)
    referenced.update(item for choice in story.dialogue_choices for item in choice.requires_inventory)
    referenced.update(required_item_ids)
    # Removing a requirement is not a request to delete its physical item.
    keep = tuple(PutEntity("item", replace(item, keep_unreferenced=True))
                 for item in story.items if item.role == "pickup"
                 and item.id in puzzle.requires and item.id not in referenced
                 and not item.keep_unreferenced)
    return _commit_many(story, (PutEntity("puzzle", updated), *keep))


def add_local_puzzle(raw: str, scene_id: str, puzzle_id: str, target_label: str,
                     target_description: str, title: str, required_item_id: str | None, final: bool) -> StudioEdit:
    """Add a real local inventory target; optionally make it the new ending.

    A route that was the ending must keep its old native object identities
    and artwork when it becomes an ordinary entrance. The solver reviews
    the complete updated story before the user adopts any change.
    """
    from .studio_preview import primary_route, rooted_room_tree
    story = parse_story_document(raw)
    if scene_id not in {scene.id for scene in story.scenes}:
        raise ValueError("Bitte einen vorhandenen Rätselraum wählen.")
    if (not puzzle_id or not puzzle_id.isascii() or not puzzle_id.isidentifier()
            or not puzzle_id[0].isalpha() or puzzle_id.lower() in {p.id.lower() for p in story.puzzles}):
        raise ValueError("Bitte eine neue gültige Rätsel-ID angeben.")
    if not all(isinstance(t,str) and t.strip() for t in (target_label,target_description,title)) or type(final) is not bool:
        raise ValueError("Objektname, Beschreibung, Erfolgsmeldung und eindeutiges Spielziel sind erforderlich.")
    if required_item_id not in {i.id for i in story.items if i.role in ("pickup", "crafted")}:
        raise ValueError("Bitte den Inventargegenstand zum Benutzen wählen.")
    operations = [PutEntity("puzzle",Puzzle(puzzle_id,title.strip(),scene_id,(required_item_id,),
                                      target_label=target_label.strip(),target_description=target_description.strip()))]
    if final and rooted_room_tree(story) and not any(p.legacy_route_index is not None for p in story.puzzles):
        operations.extend(PutEntity("puzzle",replace(p,legacy_route_index=i))
                          for i,p in enumerate(primary_route(story),1))
    return _commit_many(story,tuple(operations),final_puzzle_id=puzzle_id if final else None)


def add_npc_conversation(raw: str, scene_id: str, character_id: str, name: str,
                         description: str, opening: str) -> StudioEdit:
    """Create one visible story character and their first speakable conversation.

    A new Story has no characters/dialogues. Creating both together avoids
    requiring a pre-existing dialog node or external handwritten project JSON.
    The existing authoring proposal, validator, solver and compiler remain
    responsible for all subsequent edits.
    """
    story = parse_story_document(raw)
    if scene_id not in {scene.id for scene in story.scenes}:
        raise ValueError("Bitte einen vorhandenen Dialograum wählen.")
    if (not isinstance(character_id, str) or not character_id.isascii()
            or not character_id.isidentifier() or not character_id[0].isalpha()
            or character_id.lower() in {c.id.lower() for c in story.characters}
            or character_id.lower() in {i.id.lower() for i in story.items}):
        raise ValueError("Bitte eine neue stabile Figuren-ID aus ASCII-Buchstaben, Ziffern und _ angeben.")
    if not all(isinstance(t, str) and t.strip() for t in (name, description, opening)):
        raise ValueError("Figurenname, Beschreibung und erste Sprechzeile sind erforderlich.")
    taken = {d.id.lower() for d in story.dialogues} | {n.id.lower() for n in story.dialogue_nodes}
    prefix = character_id + "Dialogue"
    dialogue_id = prefix
    suffix = 1
    while dialogue_id.lower() in taken or (dialogue_id + "Entry").lower() in taken:
        suffix += 1
        dialogue_id = f"{prefix}{suffix}"
    entry_id = dialogue_id + "Entry"
    return _commit_many(story, (
        PutEntity("character", Character(character_id, name.strip(), description.strip(), scene_id)),
        PutEntity("dialogue", Dialogue(dialogue_id, scene_id, entry_id)),
        PutEntity("dialogue_node", DialogueNode(entry_id, dialogue_id, character_id, opening.strip())),
    ))


def change_dialogue_line(raw: str, node_id: str, text: str,
                         speaker_id: str | None = None) -> StudioEdit:
    story = parse_story_document(raw)
    node = next((node for node in story.dialogue_nodes if node.id == node_id), None)
    if node is None:
        raise ValueError("Unknown dialogue node ID")
    if not text.strip() or len(text) > 4096:
        raise ValueError("Dialogue text must be 1..4096 characters")
    speaker = speaker_id if speaker_id is not None else node.speaker_id
    dialogue = next(d for d in story.dialogues if d.id == node.dialogue_id)
    if speaker not in {character.id for character in story.characters
                       if character.scene_id == dialogue.scene_id}:
        raise ValueError("Dialogue speaker must be a character in the same scene")
    return _commit(story, PutEntity("dialogue_node", replace(
        node, text=text.strip(), speaker_id=speaker)))


def change_dialogue_next(raw: str, node_id: str, next_node_id: str | None) -> StudioEdit:
    """Set the successor of a spoken line, keeping its identity and media."""
    story = parse_story_document(raw)
    node = next((node for node in story.dialogue_nodes if node.id == node_id), None)
    if node is None or any(choice.node_id == node_id for choice in story.dialogue_choices):
        raise ValueError("Bitte eine Sprechzeile ohne eigene Antwortliste wählen.")
    return _commit(story, PutEntity("dialogue_node", replace(node, next_node_id=next_node_id or None)))


def change_dialogue_answer_list(raw: str, node_id: str, enabled: bool) -> StudioEdit:
    """Choose a directly clickable, wrapped list for the selected conversation."""
    story = parse_story_document(raw)
    node = next((node for node in story.dialogue_nodes if node.id == node_id), None)
    if node is None or type(enabled) is not bool:
        raise ValueError("Bitte einen vorhandenen Dialog und seine Antwortdarstellung wählen.")
    dialogue = next(d for d in story.dialogues if d.id == node.dialogue_id)
    return _commit(story, PutEntity("dialogue", replace(dialogue, answer_list=enabled)))


def change_dialogue_facing(raw: str, node_id: str, direction: str | None) -> StudioEdit:
    story = parse_story_document(raw)
    node = next((node for node in story.dialogue_nodes if node.id == node_id), None)
    if node is None:
        raise ValueError("Unknown dialogue node ID")
    if direction not in (None, "N", "E", "S", "W"):
        raise ValueError("Dialogue facing must be north, east, south, west or disabled")
    return _commit(story, PutEntity("dialogue_node", replace(node, face_direction=direction)))


def extend_dialogue_line(raw: str, node_id: str, new_node_id: str,
                         text: str, speaker_id: str | None = None) -> StudioEdit:
    """Append a spoken line to a terminal dialogue node (no answer required)."""
    story = parse_story_document(raw)
    parent = next((node for node in story.dialogue_nodes if node.id == node_id), None)
    if parent is None:
        raise ValueError("Unknown dialogue node ID")
    if parent.next_node_id is not None or any(choice.node_id == node_id
                                               for choice in story.dialogue_choices):
        raise ValueError("Only a terminal dialogue line can be extended")
    if (not isinstance(new_node_id, str) or not new_node_id.isascii()
            or not new_node_id.isidentifier() or not new_node_id[0].isalpha()
            or new_node_id in {node.id for node in story.dialogue_nodes}
            or not isinstance(text, str) or not text.strip() or len(text) > 4096):
        raise ValueError("New dialogue line requires a unique ASCII ID and text of 1..4096 characters")
    dialogue = next(d for d in story.dialogues if d.id == parent.dialogue_id)
    speaker = speaker_id if speaker_id is not None else parent.speaker_id
    if speaker not in {character.id for character in story.characters
                       if character.scene_id == dialogue.scene_id}:
        raise ValueError("Dialogue speaker must be a character in the same scene")
    node = DialogueNode(new_node_id, parent.dialogue_id, speaker, text.strip())
    return _commit_many(story, (PutEntity("dialogue_node", node),
                                PutEntity("dialogue_node", replace(parent, next_node_id=new_node_id))))


def save_dialogue_topic(raw: str, node_id: str, title: str, opening: str,
                        requires_inventory: list[str] | None = None) -> StudioEdit:
    """Add a topic from its main conversation, or edit the selected existing topic."""
    story = parse_story_document(raw)
    nodes = {node.id: node for node in story.dialogue_nodes}
    selected = nodes.get(node_id)
    if selected is None or not isinstance(title, str) or not title.strip() or not isinstance(opening, str) or not opening.strip():
        raise ValueError("Bitte eine bestehende Dialogzeile, Thema und erste Sprechzeile angeben.")
    active = next(d for d in story.dialogues if d.id == selected.dialogue_id)
    speaker = nodes[active.entry_node_id].speaker_id
    if requires_inventory is not None and not isinstance(requires_inventory, (list, tuple)):
        raise ValueError("Bitte benötigte Gegenstände aus dem Inventar auswählen.")
    requirements = tuple(requires_inventory or ())
    if active.topic_title is not None:
        topic = replace(active, topic_title=title.strip(), requires_inventory=requirements)
        entry = replace(nodes[active.entry_node_id], text=opening.strip())
        return _commit_many(story, (PutEntity("dialogue", topic), PutEntity("dialogue_node", entry)))
    taken = nodes.keys() | {dialogue.id for dialogue in story.dialogues}
    prefix = f"{speaker}Topic"
    suffix = 1
    while f"{prefix}{suffix}" in taken or f"{prefix}{suffix}Entry" in taken:
        suffix += 1
    key = f"{prefix}{suffix}"
    entry = DialogueNode(f"{key}Entry", key, speaker, opening.strip())
    topic = Dialogue(key, active.scene_id, entry.id, title.strip(), requirements)
    return _commit_many(story, (PutEntity("dialogue", topic), PutEntity("dialogue_node", entry)))


def add_dialogue_choice(raw: str, node_id: str, choice_id: str, text: str,
                        target_node_id: str | None = None,
                        requires_inventory: list[str] | None = None) -> StudioEdit:
    """Offer a new answer, optionally returning to an existing dialogue stage."""
    if requires_inventory is not None and not isinstance(requires_inventory, (list, tuple)):
        raise ValueError("Answer inventory requirements must be a list of IDs")
    story = parse_story_document(raw)
    node = next((item for item in story.dialogue_nodes if item.id == node_id), None)
    if node is None or node.next_node_id is not None:
        raise ValueError("Select a dialogue node without an automatic successor")
    if (not isinstance(choice_id, str) or not choice_id.isascii() or not choice_id.isidentifier()
            or not choice_id[0].isalpha() or choice_id in {choice.id for choice in story.dialogue_choices}
            or not isinstance(text, str) or not text.strip()):
        raise ValueError("Answer requires a new ASCII ID and non-empty text")
    if target_node_id == "":
        target_node_id = None
    if target_node_id is not None and (target_node_id not in {n.id for n in story.dialogue_nodes
                                                                if n.dialogue_id == node.dialogue_id}):
        raise ValueError("Answer target must be in the same dialogue")
    return _commit(story, PutEntity("dialogue_choice", DialogueChoice(
        choice_id, node_id, text.strip(), target_node_id, tuple(requires_inventory or ()))))


def change_dialogue_choice(raw: str, choice_id: str, text: str,
                           target_node_id: str | None,
                           requires_inventory: list[str] | None = None) -> StudioEdit:
    """Edit an existing answer without changing its stable identity or parent."""
    if requires_inventory is not None and not isinstance(requires_inventory, (list, tuple)):
        raise ValueError("Answer inventory requirements must be a list of IDs")
    story = parse_story_document(raw)
    choice = next((item for item in story.dialogue_choices if item.id == choice_id), None)
    if choice is None:
        raise ValueError("Unknown dialogue answer ID")
    if not isinstance(text, str) or not text.strip() or len(text) > 4096:
        raise ValueError("Answer text must be 1..4096 characters")
    if target_node_id == "":
        target_node_id = None
    parent = next(node for node in story.dialogue_nodes if node.id == choice.node_id)
    if target_node_id is not None and target_node_id not in {
            node.id for node in story.dialogue_nodes if node.dialogue_id == parent.dialogue_id}:
        raise ValueError("Answer target must be in the same dialogue")
    return _commit(story, PutEntity("dialogue_choice", replace(
        choice, text=text.strip(), next_node_id=target_node_id,
        requires_inventory=choice.requires_inventory if requires_inventory is None else tuple(requires_inventory))))


def extend_dialogue_choice(raw: str, choice_id: str, new_node_id: str,
                           text: str, speaker_id: str | None = None) -> StudioEdit:
    """Atomically attach a new response node to a previously terminal answer."""
    story = parse_story_document(raw)
    choice = next((item for item in story.dialogue_choices if item.id == choice_id), None)
    if choice is None or choice.next_node_id is not None:
        raise ValueError("Select an answer without an existing target")
    if (not isinstance(new_node_id, str) or not new_node_id.isascii()
            or not new_node_id.isidentifier() or not new_node_id[0].isalpha()
            or new_node_id in {node.id for node in story.dialogue_nodes}
            or not isinstance(text, str) or not text.strip()):
        raise ValueError("New dialogue node requires a new ASCII ID and non-empty text")
    parent = next(node for node in story.dialogue_nodes if node.id == choice.node_id)
    dialogue = next(d for d in story.dialogues if d.id == parent.dialogue_id)
    speaker = speaker_id if speaker_id is not None else parent.speaker_id
    if speaker not in {character.id for character in story.characters
                       if character.scene_id == dialogue.scene_id}:
        raise ValueError("Dialogue speaker must be a character in the same scene")
    node = DialogueNode(new_node_id, parent.dialogue_id, speaker, text.strip())
    return _commit_many(story, (PutEntity("dialogue_node", node),
                                PutEntity("dialogue_choice", replace(choice, next_node_id=new_node_id))))


def item_position(raw: str, item_id: str, *, room_widths=None) -> tuple[int, int]:
    story = parse_story_document(raw)
    item = next((i for i in story.items if i.id == item_id), None)
    if item is None or item.role == "crafted":
        raise ValueError("Position requires a physical item")
    # Explicit placements stay inspectable/editable even when the remaining
    # story exceeds the current export adapter's layout capabilities.
    placement = next((p for p in story.placements if p.item_id == item_id), None)
    if placement is not None:
        return placement.x, placement.y
    position = preview_positions(story, item.scene_id, room_widths=room_widths).get(item_id)
    if position is None:
        raise ValueError("Item does not have a visible room hotspot")
    return position


def change_position(raw: str, item_id: str, x: int, y: int) -> StudioEdit:
    story = parse_story_document(raw)
    if type(x) is not int or type(y) is not int:
        raise ValueError("Position requires integer coordinates")
    if not any(item.id == item_id and item.role != "crafted" for item in story.items):
        raise ValueError("Unknown physical item")
    return _commit(story, PutEntity("placement", Placement(item_id, x, y)))


def prepare_proposal(raw: str, edit: StudioEdit) -> StudioProposal:
    """Pin the exact version against which an author reviewed the diff."""
    return StudioProposal(canonical_story_json(parse_story_document(raw)), edit)


def accept_proposal(raw: str, proposal: StudioProposal) -> str:
    """Reject stale previews; only the explicitly reviewed bytes are committed."""
    if canonical_story_json(parse_story_document(raw)) != proposal.base_json:
        raise ValueError("Story changed since preview; please review the edit again")
    parse_story_document(proposal.edit.story_json)
    return proposal.edit.story_json


def scene_preview(raw: str, scene_id: str, *, room_widths=None) -> tuple[int, int, bytes, tuple[tuple[int, int, int], ...], tuple[tuple[str, int, int, int, int], ...]]:
    """Data-only authoring preview, independent from SCUMM exportability."""
    story = parse_story_document(raw)
    return authoring_scene_preview(story, scene_id, room_widths=room_widths)



def translation_draft(raw: str, source_language: str = "en") -> str:
    """Generate an incomplete, validated-source translation draft for Studio."""
    story = parse_story_document(raw)
    return story_authoring_template_json(story, source_language)



def validate_translation_draft(raw: str, translated_json: str) -> str:
    """Validate complete translations against the current story and charset."""
    story = parse_story_document(raw)
    game = compile_story_to_scumm(story)
    catalog = parse_catalog(translated_json)
    validate_story_catalog(game, catalog)
    charset_plan(catalog)
    return canonical_catalog_json(catalog)


def report_text(report: StoryChangeReport) -> str:
    """Human-readable and deterministic consolidation result."""
    labels = []
    for change in report.changes:
        action = "hinzugefügt" if change.before is None else "entfernt" if change.after is None else "geändert"
        topic = change.after or change.before
        if isinstance(topic, Dialogue) and topic.topic_title is not None:
            required = ", ".join(topic.requires_inventory)
            detail = f" (benötigt: {required})" if required else ""
            labels.append(f"{action}: Gesprächsthema „{topic.topic_title}“{detail}")
        elif isinstance(topic, Item) and topic.given_by_puzzle is not None:
            labels.append(f"{action}: item {change.id} „{topic.name}“ (Belohnung nach Rätsel {topic.given_by_puzzle})")
        elif isinstance(topic, Placement):
            labels.append(f"{action}: {change.kind} {change.id} bei ({topic.x}, {topic.y})")
        else:
            labels.append(f"{action}: {change.kind} {change.id}")
    for removed in report.consolidated:
        labels.append(f"konsolidiert: {removed}")
    if report.starting_scene_change:
        before,after=report.starting_scene_change
        labels.append(f"Startszene geändert: {before} → {after}")
    if report.final_goal_change:
        before,after=report.final_goal_change
        labels.append(f"Spielziel geändert: {before} → {after}")
    labels.append("Spielbarer Pfad: " + " → ".join(report.playable_path))
    if report.export_warning:
        labels.append("Hinweis: " + report.export_warning)
    return "\n".join(labels)


def author_crafting_puzzle(raw: str, puzzle_id: str, first_id: str, second_id: str,
                           result_id: str, recipe_title: str) -> StudioEdit:
    """Connect crafting to a puzzle in one reviewed Story change.

    A prepared pickup can become the crafted result without changing its ID,
    description, placement or artwork. Preserve other puzzle requirements.
    """
    from itertools import count

    story = parse_story_document(raw)
    puzzle = next((p for p in story.puzzles if p.id == puzzle_id), None)
    if puzzle is None:
        raise ValueError("Bitte das Zielrätsel wählen.")
    items = {item.id: item for item in story.items}
    if len({first_id, second_id, result_id}) != 3 or any(
            i not in items or items[i].role not in ("pickup", "crafted")
            for i in (first_id, second_id, result_id)):
        raise ValueError("Zwei verschiedene Zutaten und ein anderes vorbereitetes Inventarobjekt wählen.")
    result = items[result_id]
    if result.given_by:
        raise ValueError("Ein als Gesprächsbelohnung vergebener Gegenstand kann nicht gleichzeitig ein hergestelltes Ergebnis werden.")
    if not recipe_title.strip():
        raise ValueError("Bitte den Text der erfolgreichen Kombination eingeben.")
    rest = tuple(i for i in puzzle.requires[1:] if i != result_id)
    if first_id in rest or second_id in rest:
        raise ValueError("Eine verbrauchte Zutat darf nicht zugleich als weiterer mitzuführender Gegenstand verlangt werden.")
    recipe_ids = {i.id.lower() for i in story.recipes}
    recipe_id = next(key for i in count(1) if (key := f"Recipe{i}").lower() not in recipe_ids)
    new_puzzle = replace(puzzle, requires=(result_id, *rest))
    recipe = Recipe(recipe_id, recipe_title.strip(), (first_id, second_id), result_id)
    referenced = {i for p in story.puzzles if p.id != puzzle_id for i in p.requires}
    referenced.update(i for rec in story.recipes for i in rec.ingredients)
    referenced.update(i for choice in story.dialogue_choices for i in choice.requires_inventory)
    referenced.update(new_puzzle.requires)
    referenced.update(recipe.ingredients)
    keep = tuple(PutEntity("item", replace(item, keep_unreferenced=True))
                 for item in story.items if item.role == "pickup" and item.id in puzzle.requires
                 and item.id not in referenced and not item.keep_unreferenced)
    return _commit_many(story, (PutEntity("item", replace(result, role="crafted", keep_unreferenced=True)),
                                PutEntity("recipe", recipe), PutEntity("puzzle", new_puzzle), *keep))


def add_connected_scene(raw: str, parent_id: str, scene_id: str, title: str,
                        description: str, exit_title: str, prop_id: str | None = None,
                        prop_title: str = "", prop_description: str = "",
                        prop_x: int | None = None, prop_y: int | None = None) -> StudioEdit:
    """Create a reachable scene, its free entrance, and an optional painted prop."""
    from .story import Scene, Puzzle
    from itertools import count
    story = parse_story_document(raw)
    parent = next((scene for scene in story.scenes if scene.id == parent_id), None)
    if parent is None:
        raise ValueError("Bitte einen vorhandenen Ausgangsraum wählen.")
    if not scene_id or not scene_id.isascii() or not scene_id.isidentifier() or not scene_id[0].isalpha() or any(s.id.lower() == scene_id.lower() for s in story.scenes):
        raise ValueError("Bitte eine neue gültige Szenen-ID aus ASCII-Buchstaben, Ziffern und _ angeben.")
    if not all(t and t.strip() for t in (title, description, exit_title)):
        raise ValueError("Szenentitel, Beschreibung und Zugangstitel sind erforderlich.")
    occupied = {p.id.lower() for p in story.puzzles}
    base = f"Enter{scene_id}"
    route = base if base.lower() not in occupied else next(
        k for n in count(2) if (k := f"{base}{n}").lower() not in occupied)
    operations = [PutEntity("scene", Scene(scene_id, parent.chapter_id, title.strip(), description.strip())),
                  PutEntity("puzzle", Puzzle(route, exit_title.strip(), parent_id, (), scene_id))]
    if prop_id or prop_title or prop_description:
        if not prop_id or not prop_id.isascii() or not prop_id.isidentifier() or not prop_id[0].isalpha() or any(i.id.lower() == prop_id.lower() for i in story.items):
            raise ValueError("Bitte eine neue gültige Objekt-ID angeben.")
        if not prop_title.strip() or not prop_description.strip():
            raise ValueError("Objekttitel und Beschreibung sind erforderlich.")
        operations.append(PutEntity("item", Item(prop_id, prop_title.strip(), prop_description.strip(), scene_id, "decoration")))
        if prop_x is not None or prop_y is not None:
            if any(type(n) not in (int,float) or int(n)!=n or n<0 for n in (prop_x,prop_y)):
                raise ValueError("Bitte zwei ganzzahlige, nichtnegative Objektkoordinaten eingeben.")
            operations.append(PutEntity("placement",Placement(prop_id,int(prop_x),int(prop_y))))
    return _commit_many(story, tuple(operations))


def append_story_chapter(raw: str, parent_id: str, chapter_id: str,
                         chapter_title: str, synopsis: str, scene_id: str,
                         scene_title: str, scene_description: str,
                         evidence_name: str, evidence_description: str,
                         entrance_name: str, entrance_description: str,
                         goal_name: str, goal_description: str, goal_text: str) -> StudioEdit:
    """Continue an inventory-based ending with a reviewed, reward-gated chapter."""
    from .story import Chapter, Scene
    from .studio_preview import primary_route, rooted_room_tree
    story = parse_story_document(raw)
    previous = next(p for p in story.puzzles if p.id == story.final_puzzle_id)
    if not previous.requires:
        raise ValueError("Für diese Handlungsfortsetzung muss das bisherige Spielziel ein Inventarrätsel sein.")
    if parent_id not in {scene.id for scene in story.scenes}:
        raise ValueError("Bitte einen vorhandenen Ausgangsraum wählen.")
    def new_id(value, existing):
        return (value and value.isascii() and value.isidentifier()
                and value[0].isalpha() and value.lower() not in {x.id.lower() for x in existing})
    evidence_id, entrance_id, goal_id = (chapter_id + suffix for suffix in ("Evidence", "Entrance", "Goal"))
    if not (new_id(chapter_id, story.chapters) and new_id(scene_id, story.scenes)
            and new_id(evidence_id, story.items) and new_id(entrance_id, story.puzzles)
            and new_id(goal_id, story.puzzles)):
        raise ValueError("Kapitel- und Raum-ID müssen neu und gültig sein; auch die daraus gebildeten Rätsel- und Gegenstands-IDs dürfen noch nicht existieren.")
    if not all(isinstance(t, str) and t.strip() for t in (chapter_title, synopsis, scene_title,
            scene_description, evidence_name, evidence_description, entrance_name,
            entrance_description, goal_name, goal_description, goal_text)):
        raise ValueError("Bitte Kapitel, Raum, Übergabe, Zugang und neues Spielziel vollständig beschreiben.")
    operations = [
        PutEntity("chapter", Chapter(chapter_id, chapter_title.strip(), synopsis.strip())),
        PutEntity("scene", Scene(scene_id, chapter_id, scene_title.strip(), scene_description.strip())),
        PutEntity("item", Item(evidence_id, evidence_name.strip(), evidence_description.strip(),
                              previous.scene_id, "pickup", given_by_puzzle=previous.id)),
        PutEntity("puzzle", Puzzle(entrance_id, f"Der Zugang zu {scene_title.strip()} ist offen.",
                                  parent_id, (evidence_id,), scene_id,
                                  target_label=entrance_name.strip(),
                                  target_description=entrance_description.strip())),
        PutEntity("puzzle", Puzzle(goal_id, goal_text.strip(), scene_id, (evidence_id,),
                                  target_label=goal_name.strip(), target_description=goal_description.strip())),
    ]
    if rooted_room_tree(story) and not any(p.legacy_route_index is not None for p in story.puzzles):
        operations.extend(PutEntity("puzzle", replace(p, legacy_route_index=i))
                          for i, p in enumerate(primary_route(story), 1) if p.opens_scene_id is not None)
    return _commit_many(story, tuple(operations), final_puzzle_id=goal_id)
