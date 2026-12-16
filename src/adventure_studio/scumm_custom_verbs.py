"""Additional ordinary player verbs in the classic on-screen action strip."""
from dataclasses import dataclass

from .scumm_room_notice import RoomNoticeStep, room_notice_literal
from .scumm_verb_presentation import CUSTOM_VERB_ID, verb_visibility_commands
from .scumm_verb_text_layout import TextLayoutSlots


# These shortcuts already select classic verbs or control the stock bootstrap.
CLASSIC_KEYS = frozenset(map(ord, "wgpuolctrq"))


def action_label_key(verb_id: str) -> str:
    return f"action.{verb_id.lower()}.label"


@dataclass(frozen=True)
class CustomVerb:
    id: str
    label: str
    x: int
    y: int
    key: int | None = None
    centered: bool = False
    catalog_key: str | None = None

    def __post_init__(self):
        if not isinstance(self.id, str) or CUSTOM_VERB_ID.fullmatch(self.id) is None:
            raise ValueError("Eigene Spielaktionen brauchen eine gültige ID.")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Bitte einen Namen für die Spielaktion eingeben.")
        RoomNoticeStep(self.label, presentation="raster")
        if self.catalog_key is not None and self.catalog_key != action_label_key(self.id):
            raise ValueError("Der Textschlüssel muss zur Spielaktion gehören.")
        # A regular v6 verb outside the dedicated strip can receive a click
        # without being rendered. Only expose locations in the visible strip.
        if (type(self.x) is not int or type(self.y) is not int
                or not 0 <= self.x < 320 or not 144 <= self.y < 200):
            raise ValueError("Bitte eine Position in der sichtbaren Aktionsleiste wählen (X 0–319, Y 144–199).")
        if self.key is not None and (type(self.key) is not int or not 0 <= self.key <= 255):
            raise ValueError("Bitte eine darstellbare Taste für die Spielaktion wählen.")
        if type(self.centered) is not bool:
            raise ValueError("Für die Textposition linke Kante oder Mitte wählen.")
        if self.key in CLASSIC_KEYS:
            raise ValueError("Diese Taste wird bereits von der klassischen Bedienung verwendet.")


def validate_custom_verbs(verbs):
    if not isinstance(verbs, tuple) or any(not isinstance(verb, CustomVerb) for verb in verbs):
        raise ValueError("Eigene Spielaktionen müssen als geordnete Liste vorliegen.")
    if len({v.id for v in verbs}) != len(verbs) or len({v.label.casefold() for v in verbs}) != len(verbs):
        raise ValueError("Eigene Spielaktionen brauchen unterschiedliche Namen.")
    keys = [v.key for v in verbs if v.key]
    if len(set(keys)) != len(keys):
        raise ValueError("Zwei eigene Spielaktionen können nicht dieselbe Taste verwenden.")
    if len({(v.x, v.y) for v in verbs}) != len(verbs):
        raise ValueError("Wähle für jede eigene Spielaktion einen eigenen Startpunkt in der Leiste.")


ACTION_BAR_SLOT_LABELS = {
    "remove": "Spielaktion aus der Leiste entfernen",
    "restore": "Spielaktion wieder in die Leiste einsetzen",
}


@dataclass(frozen=True)
class ActionBarSlotStep:
    operation: str
    verb: str

    def __post_init__(self):
        if not isinstance(self.operation, str) or self.operation not in ACTION_BAR_SLOT_LABELS:
            raise ValueError("Unbekannte Aktion für den aktiven Platz in der Spielleiste.")
        if not isinstance(self.verb, str) or not CUSTOM_VERB_ID.fullmatch(self.verb):
            raise ValueError("Bitte eine eigene Spielaktion in der Aktionsleiste wählen.")

    def scummc(self):
        return f"ResRoom::AS{'Remove' if self.operation == 'remove' else 'Restore'}ActionSlot({self.verb});"


ACTION_BAR_POSITION_LABELS = {
    "move": "Spielaktion sichtbar versetzen",
    "restore_position": "Spielaktion auf Startposition zurücksetzen",
}


@dataclass(frozen=True)
class ActionBarPositionStep:
    operation: str
    verb: str
    x: int | None = None
    y: int | None = None

    def __post_init__(self):
        if not isinstance(self.operation, str) or self.operation not in ACTION_BAR_POSITION_LABELS:
            raise ValueError("Bitte eine Positionsaktion wählen.")
        if not isinstance(self.verb, str) or not CUSTOM_VERB_ID.fullmatch(self.verb):
            raise ValueError("Bitte eine eigene Spielaktion in der Aktionsleiste wählen.")
        if self.operation == "move":
            if (type(self.x) is not int or type(self.y) is not int
                    or not 0 <= self.x < 320 or not 144 <= self.y < 200):
                raise ValueError("Bitte eine Position in der sichtbaren Aktionsleiste wählen (X 0–319, Y 144–199).")
        elif self.x is not None or self.y is not None:
            raise ValueError("Die Rücksetzung verwendet die gespeicherte Startposition.")

    def scummc(self):
        x, y = (self.x, self.y) if self.operation == "move" else (-1, -1)
        return f"ResRoom::ASMoveActionPosition({self.verb},{x},{y});"


def _inject_position_actions(source, header, verbs):
    marker = "    script defaultAction(int vrb, int objA, int objB) {"
    room = "room ResRoom {"
    if source.count(marker) != 1 or header.count(room) != 1:
        raise ValueError("Unerwarteter Aufbau der nativen Aktionsleiste.")
    parts = ["    script ASMoveActionPosition(int action, int x, int y) {",
             "        if(ASRemovedActionSlot[action]) return;", "        if(x < 0) {"]
    for verb in verbs:
        parts.append(f"            if(action == {verb.id}) {{ x = {verb.x}; y = {verb.y}; }}")
    parts.extend(("        }", "        if(x < 0) return;", "        setCurrentVerb(action);",
                  "        setVerbXY(x,y);", "        redrawVerb();", "    }", "", ""))
    return (source.replace(marker, "\n".join(parts) + marker, 1),
            header.replace(room, room + "\n    script ASMoveActionPosition(int action, int x, int y);", 1))


def _definition(verb, color, high, dim, byte_for, action_labels):
    fallback = None if action_labels is not None and verb.id in action_labels.names else (
        f"setVerbName({room_notice_literal(verb.label, byte_for)});")
    return [
        f"setCurrentVerb({verb.id});",
        "initVerb();",
        *(action_labels.base(verb.id, fallback) if action_labels is not None else (fallback,)),
        f"setVerbXY({verb.x},{verb.y});",
        *(("verbCenter();",) if verb.centered else ()),
        f"setVerbColor({color});",
        f"setVerbHiColor({high});",
        f"setVerbDimColor({dim});",
        f"setVerbKey({verb.key or 0});",
    ]


def _inject_slot_actions(source, header, verbs, *, byte_for, track_availability, text_slots, action_labels):
    marker = "    script defaultAction(int vrb, int objA, int objB) {"
    dimension, room = "        dimInt(invObj,8);", "room ResRoom {"
    if any(source.count(hook) != 1 for hook in (marker, dimension)) or header.count(room) != 1:
        raise ValueError("Unerwarteter Aufbau der nativen Aktionsleiste.")
    copies = []
    for verb in verbs:
        visibility = (verb_visibility_commands(verb.id, "verbsOn") if track_availability
                      else ("if(verbsOn) setVerbOn();", "else setVerbOff();"))
        lines = (*_definition(verb, "VERB_COLOR", "VERB_HI_COLOR", "VERB_DIM_COLOR", byte_for, action_labels),
                 *text_slots.publish(verb.id, verb.key), *visibility, "redrawVerb();")
        copies.append(f"        if(action == {verb.id}) {{\n" +
                      "".join(f"            {line}\n" for line in lines) + "        }\n")
    eligible = {verb.id for verb in verbs}
    clear = action_labels.removal(eligible) if action_labels is not None else ()
    on_remove = "".join(f"        {line}\n" for line in (*text_slots.removal(eligible), *clear))
    scripts = (
        "    script ASRemoveActionSlot(int action) {\n"
        "        if(ASRemovedActionSlot[action]) return;\n"
        "        ASRemovedActionSlot[action] = 1;\n"
        + on_remove +
        "        if(sntcVerb == action || selVerb == action) {\n"
        "            sntcVerb = WalkTo;\n"
        "            resetSntc(WalkTo);\n"
        "        }\n"
        "        setCurrentVerb(action);\n"
        "        killVerb();\n"
        "    }\n\n"
        "    script ASRestoreActionSlot(int action) {\n"
        "        unless(ASRemovedActionSlot[action]) return;\n"
        "        ASRemovedActionSlot[action] = 0;\n"
        + "".join(copies) + "    }\n\n"
    )
    source = source.replace(marker, scripts + marker, 1)
    source = source.replace(dimension, dimension + "\n        dimInt(ASRemovedActionSlot,256);", 1)
    header = header.replace(room, "int* ASRemovedActionSlot;\n" + room
                           + "\n    script ASRemoveActionSlot(int action);"
                           + "\n    script ASRestoreActionSlot(int action);", 1)
    return source, header


def install_custom_verbs(source, header, verbs, *, byte_for=None, track_availability=False,
                         action_bar_verbs=(), position_verbs=(), text_slots=TextLayoutSlots(), action_labels=None):
    if not verbs:
        return source, header
    action_bar_verbs = set(action_bar_verbs) | set(position_verbs)
    start = "        setCurrentVerb(invUp);\n"
    end = "        undim(vrb);\n"
    route = "Close, TalkTo, Pull ])) {"
    if any(source.count(marker) != 1 for marker in (start, end, route)):
        raise ValueError("Unerwarteter Aufbau der nativen Aktionsleiste.")
    init, visibility, selection = [], [], []
    for verb in verbs:
        header += f"\nverb {verb.id};"
        definition = _definition(verb, "color", "hiColor", "dimColor", byte_for, action_labels)
        init.extend("        " + command for command in (definition if verb.key else definition[:-1]))
        init.extend("        " + command for command in text_slots.publish(verb.id, verb.key))
        modes = (verb_visibility_commands(verb.id, "show") if track_availability else
                 ("if(show) setVerbOn();", "else setVerbOff();"))
        refresh = (f"setCurrentVerb({verb.id});", *modes, "redrawVerb();")
        if verb.id in action_bar_verbs:
            visibility.append(f"        unless(ASRemovedActionSlot[{verb.id}]) {{")
            visibility.extend("            " + command for command in refresh)
            visibility.append("        }")
            selection.append(f"(cmd == {verb.id} && !ASRemovedActionSlot[{verb.id}])")
        else:
            visibility.extend("        " + command for command in refresh)
            selection.append(f"cmd == {verb.id}")
    source = source.replace(start, "\n".join(init) + "\n\n" + start, 1)
    source = source.replace(end, end + "\n" + "\n".join(visibility) + "\n", 1)
    # Independent comparisons leave the native isAnyOf stack list unchanged.
    source = source.replace(route, "Close, TalkTo, Pull ]) || " + " || ".join(selection) + ") {", 1)
    if action_bar_verbs:
        targets = tuple(verb for verb in verbs if verb.id in action_bar_verbs)
        source, header = _inject_slot_actions(source, header, targets,
                                              byte_for=byte_for, track_availability=track_availability,
                                              text_slots=text_slots, action_labels=action_labels)
    if position_verbs:
        source, header = _inject_position_actions(source, header, tuple(v for v in verbs if v.id in position_verbs))
    return source, header + text_slots.declarations() + "\n"
