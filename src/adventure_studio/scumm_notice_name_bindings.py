"""Resolve authored selections and bound native name expansion from the game."""
from collections import defaultdict

from .scumm_cue_condition import walk_cue_actions
from .scumm_glyph_code_copy import CopyGlyphCodeStep
from .scumm_live_caption import ApplyCaptionValueStep, SetCaptionValueStep
from .scumm_player_switch import ORIGINAL_PLAYER, SwitchPlayerStep
from .scumm_room_notice import RoomNoticeStep, RASTER_BYTES, notice_name_slot
from .scumm_verb_presentation import VerbPresentationStep


# Labels initialized by the pinned ScummC examples/road/common.scc.
_CLASSIC_LABELS = {
    "Give": "Give", "PickUp": "Pick up", "Use": "Use", "Open": "Open",
    "LookAt": "Look at", "Push": "Push", "Close": "Close", "TalkTo": "Talk to", "Pull": "Pull",
}


def _bytes(text):
    return len(text) + text.count("\n")


class NoticeNameBindings:
    def __init__(self, document, catalog=None):
        from .scumm_project import RenameActorStep, RenameObjectStep

        self.bounds = {}
        translations = {line.id: dict(line.translations).values()
                        for line in catalog.lines} if catalog is not None else {}

        def add(kind, key, *names):
            target = (kind, key)
            self.bounds[target] = max(self.bounds.get(target, 0), *(_bytes(name) for name in names))

        for room in document.rooms:
            for hotspot in room.hotspots:
                key = f"room.{room.name.lower()}.object.{hotspot.id.lower()}.label"
                add("object-name", (room.name, hotspot.id), hotspot.label, *translations.get(key, ()))
        add("actor-name", "Ego", "Beasty")
        for actor in document.actors:
            add("actor-name", actor.id, actor.display_name or "")
        icons = {icon.verb for icon in document.verb_icons}
        for verb, label in _CLASSIC_LABELS.items():
            if verb not in icons:
                add("verb-name", verb, label)
        for verb in document.custom_verbs:
            add("verb-name", verb.id, verb.label, *translations.get(verb.catalog_key, ()))

        captions = defaultdict(int)
        assignments = []
        possible_players = {ORIGINAL_PLAYER}
        for sequence in document.interaction_sequences:
            for step in sequence.steps:
                if isinstance(step, RenameObjectStep):
                    add("object-name", (sequence.room, step.hotspot_id), step.name)
                elif isinstance(step, RenameActorStep):
                    add("actor-name", step.actor_id, step.name)
                elif isinstance(step, SwitchPlayerStep):
                    possible_players.add(step.actor_id)
                elif isinstance(step, VerbPresentationStep) and step.label is not None and step.verb not in icons:
                    add("verb-name", step.verb, step.label)
                elif isinstance(step, SetCaptionValueStep):
                    captions[step.name] = max(captions[step.name], _bytes(step.text))
                elif isinstance(step, CopyGlyphCodeStep):
                    captions[step.name] = RASTER_BYTES
                elif isinstance(step, ApplyCaptionValueStep) and step.verb not in icons:
                    assignments.append(step)
        # The editor's “Spielfigur” denotes the active actor, not a
        # resource called Ego. Include authored names of switch targets.
        self.bounds["actor-name", "Ego"] = max(
            self.bounds["actor-name", "Ego"],
            *(self.bounds.get(("actor-name", actor), 0) for actor in possible_players),
        )
        for step in assignments:
            verb_key = ("verb-name", step.verb)
            if verb_key in self.bounds:
                self.bounds[verb_key] = max(self.bounds[verb_key], captions[step.name])

    def resolve(self, room, part):
        key = (part.kind, (room, part.value) if part.kind == "object-name" else part.value)
        if key not in self.bounds:
            raise ValueError("Für den aktuellen Namen ein Objekt dieses Raums, eine vorhandene Figur "
                             "oder eine Textaktion ohne festes Bildsymbol wählen.")
        operand = "VAR_EGO" if key == ("actor-name", "Ego") else part.value
        return operand, self.bounds[key]

    def validate(self, room, step):
        step.check_parts_budget(lambda part: self.resolve(room, part)[1])


def notice_name_slots(document):
    steps = [step for sequence in document.interaction_sequences for step in sequence.steps]
    steps.extend(step for cue in document.room_cues for step in walk_cue_actions(cue.steps))
    width = max((len(step.live_name_references()) for step in steps
                 if isinstance(step, RoomNoticeStep)), default=0)
    return tuple(notice_name_slot(index) for index in range(width))
