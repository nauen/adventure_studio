"""Control an existing single-object interaction without simulating player input."""
from dataclasses import dataclass
import re

from .scumm_verb_presentation import SCREEN_VERBS


# These visible actions need only the room object. Use depends on an
# inventory source; WalkTo and TalkTo have their own navigation/actor contracts.
START_ROOM_OBJECT_KIND = "Andere Objektaktion auslösen"
ROOM_OBJECT_START_VERBS = ("Open", "Close", "LookAt", "Push", "Pull")


@dataclass(frozen=True)
class StartRoomObjectStep:
    object_id: str
    verb: str

    def __post_init__(self):
        if not isinstance(self.object_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.object_id):
            raise ValueError("Bitte ein Objekt im Raum wählen.")
        if self.verb not in ROOM_OBJECT_START_VERBS:
            raise ValueError("Bitte eine vorhandene Einzelaktion des Objekts wählen.")


def room_object_start_choices(room, room_objects, sequences, source_id=None):
    """Offer one entry per authored action, including its existing variants."""
    eligible = {(item.hotspot_id, item.verb) for item in sequences
                if item.room == room and not item.story_generated}
    return tuple(
        (f"{item.label or item.id}: {SCREEN_VERBS[verb]}", f"{item.id}:{verb}")
        for item in room_objects if item.id != source_id
        for verb in ROOM_OBJECT_START_VERBS if (item.id, verb) in eligible
    )


def validate_room_object_start(step, room, source_id, room_objects, sequences):
    if f"{step.object_id}:{step.verb}" not in {
            value for _, value in room_object_start_choices(room, room_objects, sequences, source_id)}:
        raise ValueError("Bitte eine vorhandene Aktion eines anderen Objekts im selben Raum wählen.")


def room_object_start_source(step: StartRoomObjectStep, indent: str) -> str:
    obj, verb = step.object_id, step.verb
    # Owner 15 denotes the current room in the pinned classic v6 dispatcher.
    # Do not silently run an inventory version if the object was taken.
    return (f"{indent}if (getObjectOwner({obj}) == 15 && !isRoomScriptRunning({obj})\n"
            f"{indent}    && getObjectVerbEntrypoint({obj},{verb})) {{\n"
            f"{indent}    startObject(2,{obj},{verb},[ {verb}, {obj}, 0 ]);\n"
            f"{indent}}}\n")


STOP_ROOM_OBJECT_KIND = "Andere Objektaktion abbrechen"


@dataclass(frozen=True)
class StopRoomObjectStep:
    object_id: str

    def __post_init__(self):
        if not isinstance(self.object_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.object_id):
            raise ValueError("Bitte ein Objekt im Raum wählen.")


def room_object_stop_choices(room, room_objects, sequences, source_id=None):
    rows = [item for item in sequences if item.room == room]
    authored = {item.hotspot_id for item in rows if not item.story_generated}
    # stopObjectScript ends the entire object slot, not one verb. It cannot
    # safely interrupt a cutscene override or run that slot's paired cleanup.
    guarded = {item.hotspot_id for item in rows
               if item.skippable or item.block_input or item.hide_cursor or item.pause_background}
    return tuple((item.label or item.id, item.id) for item in room_objects
                 if item.id != source_id and item.id in authored - guarded)


def validate_room_object_stop(step, room, source_id, room_objects, sequences):
    if step.object_id not in {value for _, value in room_object_stop_choices(
            room, room_objects, sequences, source_id)}:
        raise ValueError("Zum Abbrechen ein anderes Objekt im Raum mit Autorenaktionen ohne Szenenbedienung wählen.")


def room_object_stop_source(step: StopRoomObjectStep, indent: str) -> str:
    obj = step.object_id
    return (f"{indent}if (getObjectOwner({obj}) == 15 && isRoomScriptRunning({obj})) "
            f"stopObjectScript({obj});\n")
