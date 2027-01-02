"""Presentation of the existing classic v6 verbs, not their game logic."""
from dataclasses import dataclass
import re

from .scumm_room_notice import RoomNoticeStep, room_notice_literal
from .scumm_room_palette_actions import RoomColor


VERB_PRESENTATION_KIND = "Spielverb beschriften oder Taste ändern"
VERB_SNAPSHOT_LABELS = {"save": "Menüsatz merken", "restore": "Menüsatz zurückholen",
                        "delete": "Menüsatz verwerfen"}
VERB_SNAPSHOT_COMMANDS = {"save": "saveVerbs", "restore": "restoreVerbs", "delete": "deleteVerbs"}
# Only visible classic verbs: the Road bootstrap keeps WalkTo as the
# default sentence action but never turns its verb slot on.
SCREEN_VERBS = {
    "Give": "Geben", "PickUp": "Aufnehmen", "Use": "Benutzen", "Open": "Öffnen",
    "LookAt": "Ansehen", "Push": "Drücken", "Close": "Schließen", "TalkTo": "Sprechen",
    "Pull": "Ziehen",
}
# Initial names use the existing Road GUI charset and positions.  They are
# independent of voice language, per-language catalogs and later script renames.
CLASSIC_ACTION_NAMES = {
    "WalkTo": "Walk to", "Give": "Give", "PickUp": "Pick up", "Use": "Use",
    "Open": "Open", "LookAt": "Look at", "Push": "Push", "Close": "Close",
    "TalkTo": "Talk to", "Pull": "Pull",
}
GERMAN_CLASSIC_ACTION_NAMES = {
    "WalkTo": "Geh zu", "Give": "Gib", "PickUp": "Nimm", "Use": "Nutze",
    "Open": "Auf", "LookAt": "Schau", "Push": "Drueck", "Close": "Zu",
    "TalkTo": "Rede", "Pull": "Zieh",
}


# Shared by the native Road menu and the existing room-color workflow.
CLASSIC_STYLE_SLOTS = (0, 6, 7, 11, 15)


@dataclass(frozen=True)
class ClassicPresentation:
    use_with: str = "with"
    return_label: str = "back"
    return_description: str = "Back to previous room."
    colors: tuple[RoomColor, ...] = ()

    def __post_init__(self):
        for value in (self.use_with, self.return_label, self.return_description):
            if (not isinstance(value, str) or not value.strip()
                    or any(not 32 <= ord(ch) < 127 for ch in value)):
                raise ValueError("Spieltexte der klassischen Bedienung benötigen druckbare ASCII-Zeichen.")
            from .scumm_assets import _scumm_string
            _scumm_string(value)
        if (not isinstance(self.colors, tuple)
                or any(not isinstance(color, RoomColor) or color.index not in CLASSIC_STYLE_SLOTS
                       for color in self.colors)
                or len({color.index for color in self.colors}) != len(self.colors)):
            raise ValueError("Bitte eindeutige Farbwerte der klassischen Bedienleiste wählen.")


def decode_classic_presentation(data):
    if data is None:
        return None
    if not isinstance(data, dict) or set(data) != {"use_with", "return_label", "return_description", "colors"}:
        raise ValueError("Ungültige Spielpräsentation.")
    colors = data["colors"]
    if (not isinstance(colors, list)
            or any(not isinstance(color, dict) or set(color) != {"index", "red", "green", "blue"}
                   for color in colors)):
        raise ValueError("Ungültige gemeinsame Bedienleistenfarben.")
    return ClassicPresentation(data["use_with"], data["return_label"], data["return_description"],
                               tuple(RoomColor(**color) for color in colors))


def validate_classic_action_labels(labels):
    if not isinstance(labels, tuple):
        raise ValueError("Spielaktionsbeschriftungen brauchen gültige Zuordnungen.")
    seen = set()
    for entry in labels:
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise ValueError("Bitte eine klassische Aktion und ihre Beschriftung angeben.")
        verb, label = entry
        if not isinstance(verb, str) or verb not in CLASSIC_ACTION_NAMES or verb in seen:
            raise ValueError("Jede klassische Aktion kann genau eine Startbeschriftung haben.")
        if not isinstance(label, str) or not label.strip() or any(not 32 <= ord(ch) < 127 for ch in label):
            raise ValueError("Die klassische Menüschrift benötigt druckbare ASCII-Zeichen (z. B. ae, oe, ue).")
        room_notice_literal(label)
        seen.add(verb)


def classic_action_names(labels=()):
    return {**CLASSIC_ACTION_NAMES, **dict(labels)}


def install_classic_action_labels(source, labels):
    """Replace only the original startup name, before any icon aliases."""
    validate_classic_action_labels(labels)
    for verb, label in labels:
        marker = (f"        setCurrentVerb({verb});\n"
                  f"        initVerb();\n"
                  f'        setVerbName("{CLASSIC_ACTION_NAMES[verb]}");')
        if source.count(marker) != 1:
            raise ValueError(f"Native Startbeschriftung für {verb} nicht eindeutig.")
        source = source.replace(marker, marker[:marker.index("setVerbName(")]
                                + f"setVerbName({room_notice_literal(label)});", 1)
    return source


FALLBACK_GAME_VERBS = {verb: label for verb, label in SCREEN_VERBS.items() if verb != "PickUp"}
VERB_AVAILABILITY_LABELS = {"available": "Anklickbar", "disabled": "Sichtbar, aber gesperrt",
                            "hidden": "Ausgeblendet"}
# Zero matches the initialized native array and the legacy default.
VERB_AVAILABILITY_MODES = {"available": 0, "disabled": 1, "hidden": 2}
CUSTOM_VERB_ID = re.compile(r"ASCustomVerb[0-9]+")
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
    background_index: int | None = None

    def __post_init__(self):
        if (not isinstance(self.verb, str)
                or self.verb not in SCREEN_VERBS and not CUSTOM_VERB_ID.fullmatch(self.verb)):
            raise ValueError("Bitte ein vorhandenes Spielverb wählen.")
        if self.availability is not None and (not isinstance(self.availability, str)
                                              or self.availability not in VERB_AVAILABILITY_MODES):
            raise ValueError("Bitte eine gültige Verfügbarkeit für das Spielverb wählen.")
        if self.background_index is not None and (type(self.background_index) is not int
                                                  or not 0 <= self.background_index <= 255):
            raise ValueError("Der Texthintergrund braucht einen Palettenplatz von 0 bis 255.")
        if all(value is None for value in (self.label, self.key, self.availability, self.background_index)):
            raise ValueError("Bitte Beschriftung, Taste, Verfügbarkeit oder Texthintergrund ändern.")
        if self.label is not None:
            RoomNoticeStep(self.label, presentation="raster")
        if self.key is not None and (type(self.key) is not int or not 0 <= self.key <= 255):
            raise ValueError("Das Tastenkürzel braucht einen darstellbaren SCUMM-Tastenwert.")


@dataclass(frozen=True)
class VerbSnapshotStep:
    operation: str
    verbs: tuple[str, ...]
    bank: int

    def __post_init__(self):
        if not isinstance(self.operation, str) or self.operation not in VERB_SNAPSHOT_COMMANDS:
            raise ValueError("Ungültige Aktion für Menüsatz.")
        if (not isinstance(self.verbs, tuple) or not self.verbs
                or any(not isinstance(verb, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", verb)
                       for verb in self.verbs)
                or len(set(self.verbs)) != len(self.verbs)):
            raise ValueError("Für den Menüsatz unterschiedliche vorhandene Spielaktionen wählen.")
        # ScummVM v2.9.0 saves the bank as a byte. Zero means an active slot.
        if type(self.bank) is not int or not 1 <= self.bank <= 255:
            raise ValueError("Ein Menüsatz braucht eine ganze Nummer von 1 bis 255.")

    def scummc(self, indent, text_slots=None, action_labels=None):
        command = VERB_SNAPSHOT_COMMANDS[self.operation]
        lines = []
        for verb in self.verbs:
            if text_slots is not None:
                lines.extend(text_slots.snapshot(self.operation, verb, self.bank))
            label_state = () if action_labels is None else action_labels.snapshot(self.operation, verb, self.bank)
            if self.operation == "save":
                lines.extend(label_state)
            lines.append(f"{command}({verb},{verb},{self.bank});")
            if self.operation != "save":
                lines.extend(label_state)
        return "".join(indent + line + "\n" for line in lines)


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


def validate_cursor_action_order(order, custom_verbs=()):
    verbs = (*SCREEN_VERBS, *custom_verbs)
    if (not isinstance(order, tuple)
            or any(not isinstance(verb, str) or CUSTOM_VERB_ID.fullmatch(verb) is None for verb in custom_verbs)
            or any(not isinstance(verb, str) or verb not in verbs for verb in order)
            or len(set(order)) != len(order)):
        raise ValueError("Für den Zeigerwechsel unterschiedliche vorhandene Spielaktionen wählen.")


def inject_cursor_action_cycle(source, order, custom_verbs=()):
    """Opt-in native scene mouse routing with the normal sentence dispatcher."""
    validate_cursor_action_order(order, custom_verbs)
    if not order:
        return source
    if source.count("dimInt(ASVerbAvailability,256);") != 1:
        raise ValueError("Der Zeigerwechsel benötigt die native Spielaktions-Verfügbarkeit.")
    state = "int* invObj;\n"
    init = "        VAR_MAINMENU_KEY = 319;\n"
    input_point = "        // A verb was clicked\n"
    locals_marker = "    script inputHandler(int area,int cmd, int btn) {\n        int vrb,obj,objB,x;\n"
    if any(source.count(marker) != 1 for marker in (state, init, input_point, locals_marker)):
        raise ValueError("Native Eingabestelle für den Zeigerwechsel fehlt.")
    count = len(order)
    source = source.replace(state, state + "int* ASCursorActions;\nint ASCursorSlot;\n", 1)
    entries = "".join(f"        ASCursorActions[{i}] = {verb};\n" for i, verb in enumerate(order))
    source = source.replace(init, init + f"        dimInt(ASCursorActions,{count});\n"
                            "        ASCursorSlot = -1;\n" + entries, 1)
    # Road resets its sentence selection after dispatch; only the cursor
    # cycle index persists. Inventory prepositions still own their second operand.
    toolbar = f"isAnyOf(cmd,[{','.join(SCREEN_VERBS)}])"
    toolbar += "".join(f" || cmd == {verb}" for verb in custom_verbs)
    hooks = (
        f"        if (area == 1 && ({toolbar})) {{\n"
        "            ASCursorSlot = -1;\n"
        f"            for(x = 0; x < {count}; x++) if(ASCursorActions[x] == cmd) ASCursorSlot = x;\n"
        "        }\n"
        "        if (area == 2 && btn == 2) {\n"
        f"            for(x = 0; x < {count}; x++) {{\n"
        "                ASCursorSlot++;\n"
        f"                if (ASCursorSlot >= {count}) ASCursorSlot = 0;\n"
        "                vrb = ASCursorActions[ASCursorSlot];\n"
        "                if (!ASVerbAvailability[vrb]) {\n"
        "                    resetSntc(vrb);\n"
        "                    mouseWatch();\n"
        "                    return;\n"
        "                }\n"
        "            }\n"
        "            ASCursorSlot = -1;\n"
        "            resetSntc(0);\n"
        "            mouseWatch();\n"
        "            return;\n"
        "        }\n"
        "        if (area == 2 && btn == 1 && ASCursorSlot >= 0 && !sntcPrepo) {\n"
        "            vrb = ASCursorActions[ASCursorSlot];\n"
        "            if (!ASVerbAvailability[vrb]) resetSntc(vrb);\n"
        "            else {\n"
        "                ASCursorSlot = -1;\n"
        "                resetSntc(0);\n"
        "            }\n"
        "        }\n\n"
    )
    return source.replace(input_point, hooks + input_point, 1)


# Bitmap verbs draw to 8-pixel strips. The classic action rows are 14
# pixels apart, so a one-strip-high symbol cannot cover the next row.
VERB_ICON_WIDTH, VERB_ICON_HEIGHT = 24, 8


def verb_icon_object(item_id, *, disabled=False):
    return f"ASVerb{'Dim' if disabled else 'Icon'}_{item_id}_Image"


def verb_icon_pixels(sprite, size, *, disabled=False):
    """Fit the actual artwork into the classic action slot without RGB remapping."""
    from PIL import Image

    image = Image.frombytes("L", size, sprite)
    bounds = image.getbbox()
    if bounds is not None:
        image = image.crop(bounds)
        image.thumbnail((VERB_ICON_WIDTH, VERB_ICON_HEIGHT), Image.Resampling.NEAREST)
    result = Image.new("L", (VERB_ICON_WIDTH, VERB_ICON_HEIGHT))
    if bounds is not None:
        result.paste(image, ((VERB_ICON_WIDTH - image.width) // 2, (VERB_ICON_HEIGHT - image.height) // 2))
    pixels = result.tobytes()
    if disabled:
        # Stock drawVerbBitmap ignores the native dim color. Stipple the
        # artwork using its existing palette indices and background, not RGB.
        pixels = bytes(index if (i // VERB_ICON_WIDTH + i % VERB_ICON_WIDTH) % 2 else 0
                       for i, index in enumerate(pixels))
        if pixels == result.tobytes() and any(pixels):
            pixels = bytes(index if (i // VERB_ICON_WIDTH + i % VERB_ICON_WIDTH) % 2 == 0 else 0
                           for i, index in enumerate(pixels))
    return pixels


def install_verb_icon_objects(source, header, bindings):
    """Declare one native image pair per used inventory asset."""
    if not bindings:
        return source, header
    marker = "    // the inventory icons\n"
    declaration = "    // Inventory objects\n"
    if source.count(marker) != 1 or header.count(declaration) != 1:
        raise ValueError("Unerwarteter Aufbau der nativen Symbolressourcen.")
    names = [verb_icon_object(item_id, disabled=disabled)
             for item_id in sorted(set(bindings.values())) for disabled in (False, True)]
    definitions = "".join(
        f'    object {name} {{\n'
        f'        x = 0;\n        w = {VERB_ICON_WIDTH};\n        h = {VERB_ICON_HEIGHT};\n'
        f'        name = "{name}";\n'
        f'        states = {{ {{ 0, 0, "{name}.bmp" }} }};\n'
        '        state = 1;\n    }\n'
        for name in names
    )
    return (source.replace(marker, marker + definitions, 1),
            header.replace(declaration, declaration + "".join(f"    object {name};\n" for name in names), 1))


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
        pattern = (re.escape(init) + r'        setVerbName\(([^\n]+)\);\n'
                   r'        setVerbXY\((\d+),(\d+)\);\n')
        found = list(re.finditer(pattern, source))
        if len(found) != 1:
            raise ValueError(f"Native Beschriftung für {verb} nicht eindeutig.")
        default, x, y = found[0].groups()
        left = int(x) // 8 * 8
        alias_setup = (
            f"        setCurrentVerb({alias});\n        initVerb();\n"
            f"        setVerbName({default});\n        setVerbOff();\n"
        )
        # The bitmap starts on this strip; pin the click rectangle to it
        # rather than preserving the text's unaligned left edge.
        replace_one(found[0][0], alias_setup + init + f"        setVerbObject({obj},ResRoom);\n"
                    f"        setVerbXY({left},{y});\n")
    replace_one(update, update + "\n" + "\n".join(case_lines))
    return source, header + "\n" + "\n".join(declarations) + "\n"


def emit_verb_presentation(step, indent, byte_for=None, *, graphic_verbs=(), text_slots=None, action_labels=None):
    verb = f"setCurrentVerb({step.verb});"
    label = None if step.label is None else f"setVerbName({room_notice_literal(step.label, byte_for)});"
    if label is not None and step.verb in graphic_verbs:
        commands = [f"setCurrentVerb(ASCaption{step.verb});", label, verb]
    else:
        commands = [verb] if label is None else [verb, label]
    if label is not None and action_labels is not None:
        commands.extend(action_labels.override(step.verb))
    if step.key is not None:
        if text_slots is not None:
            commands.extend(text_slots.update_key(step.verb, step.key))
        commands.append(f"setVerbKey({step.key});")
    if step.background_index is not None:
        commands.append(f"setVerbBackColor({step.background_index});")
    if step.availability is not None:
        commands.append(f"ASVerbAvailability[{step.verb}] = {VERB_AVAILABILITY_MODES[step.availability]};")
        if step.verb in graphic_verbs and step.availability != "hidden":
            obj = verb_icon_object(graphic_verbs[step.verb], disabled=step.availability == "disabled")
            commands.append(f"setVerbObject(ResRoom::{obj},ResRoom);")
        commands.extend(verb_visibility_commands(step.verb, "verbsOn"))
    commands.append("redrawVerb();")
    return "".join(indent + line + "\n" for line in commands)
