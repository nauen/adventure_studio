"""Presentation of the existing classic v6 verbs, not their game logic."""
from dataclasses import dataclass
import re

from .scumm_room_notice import RoomNoticeStep, room_notice_literal


VERB_PRESENTATION_KIND = "Spielverb beschriften oder Taste ändern"
# Only visible classic verbs: the Road bootstrap keeps WalkTo as the
# default sentence action but never turns its verb slot on.
SCREEN_VERBS = {
    "Give": "Geben", "PickUp": "Aufnehmen", "Use": "Benutzen", "Open": "Öffnen",
    "LookAt": "Ansehen", "Push": "Drücken", "Close": "Schließen", "TalkTo": "Sprechen",
    "Pull": "Ziehen",
}
VERB_AVAILABILITY_LABELS = {"available": "Anklickbar", "disabled": "Sichtbar, aber gesperrt",
                            "hidden": "Ausgeblendet"}
# Zero matches the initialized native array and the legacy default.
VERB_AVAILABILITY_MODES = {"available": 0, "disabled": 1, "hidden": 2}
SPECIAL_KEYS = {"Keine Taste": 0, "Rücktaste": 8, "Tab": 9, "Enter": 13,
                "Leertaste": 32, "Entf": 127}


@dataclass(frozen=True)
class VerbIconBinding:
    verb: str
    item_id: str

    def __post_init__(self):
        if not isinstance(self.verb, str) or self.verb not in SCREEN_VERBS:
            raise ValueError("Bitte ein sichtbares klassisches Spielverb wählen.")
        if not isinstance(self.item_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.item_id):
            raise ValueError("Bitte ein vorhandenes Inventarsymbol wählen.")


@dataclass(frozen=True)
class VerbPresentationStep:
    verb: str
    label: str | None = None
    key: int | None = None
    availability: str | None = None

    def __post_init__(self):
        if not isinstance(self.verb, str) or self.verb not in SCREEN_VERBS:
            raise ValueError("Bitte ein vorhandenes Spielverb wählen.")
        if self.availability is not None and (not isinstance(self.availability, str)
                                              or self.availability not in VERB_AVAILABILITY_MODES):
            raise ValueError("Bitte eine gültige Verfügbarkeit für das Spielverb wählen.")
        if self.label is None and self.key is None and self.availability is None:
            raise ValueError("Bitte die Beschriftung, Taste oder Verfügbarkeit des Spielverbs ändern.")
        if self.label is not None:
            RoomNoticeStep(self.label, presentation="raster")
        if self.key is not None and (type(self.key) is not int or not 0 <= self.key <= 255):
            raise ValueError("Das Tastenkürzel braucht einen darstellbaren SCUMM-Tastenwert.")


def key_from_form(value):
    if not value:
        return None
    if isinstance(value, str) and value in SPECIAL_KEYS:
        return SPECIAL_KEYS[value]
    if isinstance(value, str) and len(value) == 1 and value.isascii() and value.isprintable():
        return ord(value.lower())
    raise ValueError("Bitte ein einzelnes Tastenkürzel oder „Keine Taste“ wählen.")


def key_for_form(value):
    if value is None:
        return None
    return next((name for name, code in SPECIAL_KEYS.items() if code == value), chr(value))


def verb_visibility_commands(slot, show):
    mode = f"ASVerbAvailability[{slot}]"
    return (f"if(!({show}) || {mode} == 2) setVerbOff();",
            f"else if({mode} == 1) verbDim();",
            "else setVerbOn();")


def inject_classic_verb_availability(source, header):
    """Preserve author visibility when the Road UI hides, redraws or dispatches verbs."""
    controls = "bit verbsOn,cursorOn,cursorLoaded;"
    slots = "        dimInt(invObj,8);"
    show = ("            setCurrentVerb(vrb[i]);\n"
            "            if(show)\n                setVerbOn();\n            else\n                setVerbOff();")
    restore_alt = "                    setCurrentVerb(altVerb);\n                    setVerbOn();"
    pick_alt = "            if(alt != altVerb) {"
    dispatch_verb = "            resetSntc(cmd);"
    dispatch_sentence = "            doSentence(sntcVerb,sntcObjA,0,sntcObjB);"
    header_marker = "// The action verbs"
    anchors = (controls, slots, show, pick_alt, dispatch_verb, dispatch_sentence)
    if any(source.count(marker) != 1 for marker in anchors) or source.count(restore_alt) != 2 or header.count(header_marker) != 1:
        raise ValueError("Unexpected upstream verb availability layout")
    # SCUMM v6 uses byte-valued public verb IDs; zero means available.
    source = source.replace(controls, "bit cursorOn,cursorLoaded;", 1)
    source = source.replace(slots, slots + "\n        dimInt(ASVerbAvailability,256);", 1)
    refresh = "\n".join("            " + line for line in verb_visibility_commands("vrb[i]", "show"))
    source = source.replace(show, "            setCurrentVerb(vrb[i]);\n" + refresh, 1)
    refresh = "\n".join("                    " + line for line in verb_visibility_commands("altVerb", "verbsOn"))
    source = source.replace(restore_alt, "                    setCurrentVerb(altVerb);\n" + refresh)
    source = source.replace(pick_alt, "            if(alt && ASVerbAvailability[alt]) alt = 0;\n" + pick_alt, 1)
    for statement, guard in ((dispatch_verb, "cmd"), (dispatch_sentence, "sntcVerb")):
        source = source.replace(statement, f"            if(ASVerbAvailability[{guard}]) return;\n" + statement, 1)
    return source, header.replace(header_marker, "bit verbsOn;\nint* ASVerbAvailability;\n\n" + header_marker, 1)


def install_verb_graphics(source, header, objects):
    """Use native room images for the real slots; keep %v text in hidden aliases."""
    if not objects:
        return source, header
    if (set(objects) - SCREEN_VERBS.keys()
            or any(not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value)
                   for value in objects.values())):
        raise ValueError("Grafische Spielverben brauchen gültige Ressourcen.")

    def replace_one(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError("Unerwarteter Aufbau der nativen Spielverben.")
        source = source.replace(before, after, 1)

    caption = "ASCaptionVerb"
    replace_one("%v{sntcVerb}", "%v{ASCaptionVerb}")
    start = "        sntcVerb = WalkTo;"
    replace_one(start, start + f"\n        {caption} = WalkTo;")
    update = "                sntcVerb = vrb;"
    case_lines = [f"                {caption} = vrb;"]
    declarations = [f"int {caption};"]
    for verb, obj in sorted(objects.items()):
        alias = "ASCaption" + verb
        declarations.append(f"verb {alias};")
        case_lines.append(f"                if(vrb == {verb}) {caption} = {alias};")
        init = f"        setCurrentVerb({verb});\n        initVerb();\n"
        pattern = re.escape(init) + r'        setVerbName\(([^\n]+)\);\n'
        found = list(re.finditer(pattern, source))
        if len(found) != 1:
            raise ValueError(f"Native Beschriftung für {verb} nicht eindeutig.")
        default = found[0][1]
        alias_setup = (
            f"        setCurrentVerb({alias});\n        initVerb();\n"
            f"        setVerbName({default});\n        setVerbOff();\n"
        )
        replace_one(found[0][0], alias_setup + init + f"        setVerbObject({obj},ResRoom);\n")
    replace_one(update, update + "\n" + "\n".join(case_lines))
    return source, header + "\n" + "\n".join(declarations) + "\n"


def emit_verb_presentation(step, indent, byte_for=None, *, graphic_verbs=()):
    verb = f"setCurrentVerb({step.verb});"
    label = None if step.label is None else f"setVerbName({room_notice_literal(step.label, byte_for)});"
    if label is not None and step.verb in graphic_verbs:
        commands = [f"setCurrentVerb(ASCaption{step.verb});", label, verb]
    else:
        commands = [verb] if label is None else [verb, label]
    if step.key is not None:
        commands.append(f"setVerbKey({step.key});")
    if step.availability is not None:
        commands.append(f"ASVerbAvailability[{step.verb}] = {VERB_AVAILABILITY_MODES[step.availability]};")
        commands.extend(verb_visibility_commands(step.verb, "verbsOn"))
    commands.append("redrawVerb();")
    return "".join(indent + line + "\n" for line in commands)
