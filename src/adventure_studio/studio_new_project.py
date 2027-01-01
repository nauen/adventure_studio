"""Start an independent editable adventure without hand-written project JSON."""
from dataclasses import replace
import re
import unicodedata

from .story import Chapter, Scene, Item, Puzzle, Story, verify_story
from .story_document import canonical_story_json, parse_story_document
from .studio_project import canonical_studio_project
from .studio_sequences import compose_story_project
from .scumm_project import parse_document, canonical_json, RoomCue
from .scumm_room_palette_actions import RoomColor


def _identifier(text, prefix):
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return prefix + "".join(word.capitalize() for word in re.findall("[A-Za-z0-9]+", ascii_text))[:48]


def new_adventure(chapter, synopsis, start, start_description, goal, goal_description,
                  item, item_description, ending, current_native=None, reuse_hero=False, reuse_style=False):
    """Build only the new story and, if requested, its selected original hero."""
    required = (chapter, synopsis, start, start_description, item, item_description, ending)
    if any(not isinstance(value, str) or not value.strip() for value in required):
        raise ValueError("Bitte Kapitel, Handlung, Startszene, Gegenstand und Erfolgstext ausfüllen.")
    chapter, synopsis, start, start_description, item, item_description, ending = (s.strip() for s in required)
    goal = (goal or "").strip()
    if goal and not (goal_description or "").strip():
        raise ValueError("Bitte die Zielszene beschreiben.")
    chapter_id = _identifier(chapter, "Chapter")
    start_id = _identifier(start, "Start")
    item_id = _identifier(item, "Item")
    goal_id = _identifier(goal, "Goal") if goal else None
    scenes = (Scene(start_id, chapter_id, start, start_description),)
    if goal_id:
        scenes += (Scene(goal_id, chapter_id, goal, goal_description.strip()),)
    story = Story((Chapter(chapter_id, chapter, synopsis),), scenes, (),
                  (Item(item_id, item, item_description, start_id),),
                  (Puzzle("FirstGoal", ending, start_id, (item_id,), goal_id),),
                  start_id, "FirstGoal")
    return new_story_project(canonical_story_json(story),current_native,reuse_hero,reuse_style)


def new_story_project(story_raw,current_native=None,reuse_hero=False,reuse_style=False):
    """Create the independent editable project from a fully reviewed Story."""
    story=parse_story_document(story_raw)
    verify_story(story)
    story_raw=canonical_story_json(story)
    native = parse_document(compose_story_project(story_raw))
    native = replace(native, rooms=tuple(replace(room, demo_walk_to_x=None, demo_walk_to_y=None) for room in native.rooms))
    if reuse_hero or reuse_style:
        if current_native is None:
            raise ValueError("Bitte zuerst ein eigenes Projekt als Medienvorlage öffnen.")
        current = parse_document(current_native)
    if reuse_hero:
        hero = next((c for c in current.costumes if c.name == current.ego_costume), None)
        if hero is None:
            raise ValueError("Im geöffneten Projekt ist keine eigene Spielfigur gewählt.")
        # A complete independent Story may already contain generated NPC
        # costumes and actors. Reuse just the chosen hero without dropping
        # those required starter resources or overwriting one of their IDs.
        occupied={c.name:c for c in native.costumes}
        if hero.name in occupied and occupied[hero.name]!=hero:
            name="HeroVorlage"
            while name in occupied:
                name += "_"
            hero=replace(hero,name=name)
        native = replace(native,costumes=native.costumes+((hero,) if hero.name not in occupied else ()),ego_costume=hero.name)
    if reuse_style:
        profile = next((cue for cue in current.room_cues if cue.start_on_entry and not cue.repeat_until_stopped
                        and not cue.on_cancel and cue.steps and all(isinstance(step,RoomColor) and 0<=step.index<16 for step in cue.steps)),None)
        if profile is None:
            raise ValueError("Die Vorlage enthält keine reine Bedienleisten-Farbgestaltung.")
        native = replace(native, room_cues=tuple(RoomCue(room.name,"Cue1",profile.label,profile.steps,start_on_entry=True) for room in native.rooms))
    return canonical_studio_project(story_raw, canonical_json(native))
