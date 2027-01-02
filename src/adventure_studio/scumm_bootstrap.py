"""Retarget an explicit external GPL ScummC demo bootstrap for integration tests.

The Adventure Studio repository does not bundle that upstream runtime.
This is a research adapter, not the final independently written bootstrap.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from .scumm_actor_leave import ActorLeaveStep
from .scumm_walk_target import (FaceActorTargetStep, PlaceActorAtObjectStep, WalkActorTargetStep,
                                face_actor_target_source, place_actor_at_object_source, walk_actor_target_source)

from .scumm_direction import actor_facing_angle
from .scumm_music_stop_all import StopAllMusicStep
from .scumm_music_master_level import (ReadMasterMusicLevelStep, SetMasterMusicLevelStep,
                                     master_music_commands)
from .scumm_glyph_code_copy import CopyGlyphCodeStep, glyph_code_copy_commands
from .scumm_live_caption import SetCaptionValueStep, ClearCaptionValueStep, ApplyCaptionValueStep
from .scumm_costume_sound import actor_costume_sound_symbol, costume_sound_table
from .scumm_room_routes import remap_room_route
from .scumm_stamp_room_object import StampRoomObjectStep
from .scumm_room_shadow import ActorShadowStep, RoomShadowStep
from .scumm_player_switch import SwitchPlayerStep
from .scumm_game_state_sample import SampleGameStateStep, actor_state_subject, game_state_expression, object_state_subject
from .scumm_room_box_queries import SampleRoomBoxStep
from .scumm_held_key import HeldKeySample
from .scumm_actor_local_value import ActorLocalReadStep, ActorLocalWriteStep
from .scumm_actor_approach_width import SetActorApproachWidthStep, SampleActorApproachWidthStep
from .scumm_actor_point_query import SampleActorAtPoint
from .scumm_playfield_pixel import SamplePlayfieldPixelStep
from .scumm_palette_lookup import SamplePaletteColorStep
from .scumm_cursor import ObjectImageCursorStep, PlayfieldCursorStep, RestoreProjectCursorStep
from .scumm_frame_wait import StopActiveMessage, WaitForActiveMessage, WaitScriptUpdates
from .scumm_speech_placement import emit_positioned_speech
from .scumm_assets import DEFAULT_INVENTORY_LAYOUT, inventory_layout, object_state_code, refresh_object_children, direct_dialogue_scroll_code

# Bottom HUD row, below the three standard verbs and outside the room bitmap.
LANGUAGE_VERB_ROW = 193
SCREEN_LANGUAGE_GUI_MAX = 5

# Road's types 0–2 own cursor and verb visibility. An explicitly authored
# scene owns both native counters instead, but still uses the engine override.
_AUTHORED_SCENE_CONTROLS = -1


def inject_playfield_verb_redraw(source: str, header: str) -> tuple[str, str]:
    """Redraw active native slots without re-enabling or recreating a slot."""
    marker = "    // turn on all the verb for the interface"
    if source.count(marker) != 1 or header.count("room ResRoom {") != 1:
        raise ValueError("Unexpected upstream playfield layout")
    body = (
        "    script ASPreparePlayfield() {\n"
        # The sentence is a real native verb slot. Hide it before changing
        # virtual screens; mouseWatch can otherwise paint it into the artwork.
        "        setCurrentVerb(SntcLine);\n"
        "        setVerbOff();\n"
        "        redrawVerb();\n"
        "    }\n\n"
        "    script ASRedrawActiveVerbs() {\n"
        "        int ASPlayfieldVerb;\n"
        "        setCurrentVerb(SntcLine);\n"
        "        if(verbsOn) setVerbOn();\n"
        "        else setVerbOff();\n"
        # v6 public verb IDs are byte-valued; getVerbSlot selects only an active bank.
        "        for(ASPlayfieldVerb = 1; ASPlayfieldVerb <= 255; ASPlayfieldVerb++) {\n"
        "            setCurrentVerb(ASPlayfieldVerb);\n"
        "            redrawVerb();\n"
        "        }\n"
        "    }\n\n"
    )
    return source.replace(marker, body + marker, 1), header.replace(
        "room ResRoom {", "room ResRoom {\n    script ASPreparePlayfield();\n    script ASRedrawActiveVerbs();", 1)


def inject_gameplay_controls(source: str, header: str, *, absolute=False) -> tuple[str, str]:
    """Road, scenes and authoring each own one independently balanced hold."""
    marker = "    // setup the cursor"
    room = "room ResRoom {"
    flags = "bit verbsOn,cursorOn,cursorLoaded;"
    if any(text.count(part) != 1 for text, part in ((source, marker), (source, flags), (header, room))):
        raise ValueError("Unexpected upstream gameplay control layout")
    body = ""
    for state, native in (("Input", "UserPut"), ("Pointer", "Cursor")):
        body += (f"    script ASHold{state}(int hold) {{\n"
                 f"        if (ASHolding{state} != hold) {{\n"
                 f"            if (hold) soft{native}Off();\n"
                 f"            else soft{native}On();\n"
                 f"            ASHolding{state} = hold;\n"
                 "        }\n"
                 "    }\n\n")
        header = header.replace(room, f"{room}\n    script ASHold{state}(int hold);", 1)
    source = source.replace(flags, flags + "\nbit ASHoldingInput,ASHoldingPointer;", 1)
    source = source.replace(marker, body + marker, 1)
    for hard, soft in (("cursorOn", "softCursorOn"), ("cursorOff", "softCursorOff"),
                       ("userPutOn", "softUserPutOn"), ("userPutOff", "softUserPutOff")):
        command = f"        {hard}();"
        if source.count(command) != 1:
            raise ValueError(f"Unexpected upstream gameplay control hook: {hard}")
        source = source.replace(command, f"        {soft}();", 1)
    if absolute:
        # Keep the existing logical Road cursor flag; only its two actual
        # channel leases are independent. Reset invalidates earlier leases,
        # not future holds or any lease on the other channel.
        helpers = ""
        for channel, native, hard in (("Input", "UserPut", "userPut"), ("Pointer", "Cursor", "cursor")):
            epoch = f"ASControlEpoch{channel}"
            road = f"ASRoadHolding{channel}"
            header = header.replace(room, f"{room}\n    script ASSet{channel}(int enabled);", 1)
            header += f"\nint {epoch};\n"
            source = source.replace(flags, f"{flags}\nbit {road};", 1)
            for direction, hold in (("On", 0), ("Off", 1)):
                line = f"        soft{native}{direction}();"
                if source.count(line) != 1:
                    raise ValueError(f"Unexpected Road control ownership: {native}{direction}")
                source = source.replace(line, f"        ASRoadHold{channel}({hold});", 1)
            helpers += (f"    script ASRoadHold{channel}(int hold) {{\n"
                        f"        if ({road} != hold) {{\n"
                        f"            if (hold) soft{native}Off();\n"
                        f"            else soft{native}On();\n"
                        f"            {road} = hold;\n"
                        "        }\n"
                        "    }\n"
                        f"    script ASSet{channel}(int enabled) {{\n"
                        f"        {epoch}++;\n"
                        f"        ASHolding{channel} = 0;\n"
                        f"        {road} = 0;\n"
                        f"        if (enabled) {hard}On();\n"
                        f"        else {hard}Off();\n"
                        "    }\n\n")
        source = source.replace(marker, helpers + marker, 1)
        # Native counters begin disabled until Road's first showCursor.
        # Its initial hold already exists in the engine; do not subtract
        # another count just to register ownership for the first release.
        start = "        VAR_CUTSCENE_START_SCRIPT = cutsceneStart;"
        if source.count(start) != 1:
            raise ValueError("Unexpected Road startup control ownership")
        source = source.replace(start, f"        ASRoadHoldingInput = 1;\n"
                                       f"        ASRoadHoldingPointer = 1;\n{start}", 1)
    return source, header


def gameplay_control_action(step) -> str:
    absolute = step.operation.startswith("hard_")
    channel, state = step.operation.removeprefix("hard_").split("_")
    target = "Input" if channel == "input" else "Pointer"
    if absolute:
        return f"ResRoom::ASSet{target}({int(state == 'on')});"
    return f"ResRoom::ASHold{target}({int(state == 'off')});"


def inject_object_fallback(source: str, header: str) -> tuple[str, str]:
    from .scumm_project import OBJECT_FALLBACK_VERB

    marker = """            do breakScript() until(cursorOn);
        } else {
            //otherwise use our default:
"""
    if source.count(marker) != 1:
        raise ValueError("Unexpected ScummC sentence fallback hook")
    # Resolve explicit verbs first. A native FF would also answer internal
    # Preposition, Icon and SetBoxes lookups and alter ordinary controls.
    branch = (f"            do breakScript() until(cursorOn);\n"
              f"        }} else if(vrb != WalkTo && vrb != PickUp"
              f" && getObjectVerbEntrypoint(objA,{OBJECT_FALLBACK_VERB})) {{\n"
              f"            startObject(2,objA,{OBJECT_FALLBACK_VERB},[ vrb, objA, objB ]);\n"
              "            do breakScript() until(cursorOn);\n"
              "        } else {\n            //otherwise use our default:\n")
    return source.replace(marker, branch, 1), header + f"\nverb {OBJECT_FALLBACK_VERB};\n"


def inject_guarded_verb_fallback(source, header, *, object_fallback):
    # ScummC reserves the lower-case resource keyword "actor".
    signature = "script ASGuardFallback(int vrb, int objA, int objB, int targetActor)"
    marker = "    script keyboardHandler(int key) {"
    room = "room ResRoom {"
    if source.count(marker) != 1 or header.count(room) != 1:
        raise ValueError("Unexpected ScummC fallback interface")
    object_path = ""
    if object_fallback:
        from .scumm_project import OBJECT_FALLBACK_VERB
        object_path = (f"        if (getObjectVerbEntrypoint(objA,{OBJECT_FALLBACK_VERB})) {{\n"
                       f"            startObject(2,objA,{OBJECT_FALLBACK_VERB},[vrb,objA,objB]);\n"
                       "            return;\n        }\n")
    definition = (f"    {signature} {{\n" + object_path
                  + "        defaultAction(vrb, targetActor ? targetActor : objA, objB);\n    }\n\n")
    return (source.replace(marker, definition + marker, 1),
            header.replace(room, f"{room}\n    {signature};", 1))


def inject_unhandled_action_cues(source: str, cues, *, filtered_cues=()) -> str:
    """Replace default feedback, not explicit actions or classic state changes."""
    if not cues and not filtered_cues:
        return source
    from .scumm_verb_presentation import CUSTOM_VERB_ID, FALLBACK_GAME_VERBS

    marker = "    script defaultAction(int vrb, int objA, int objB) {\n"
    if source.count(marker) != 1:
        raise ValueError("Unexpected ScummC fallback handler layout")

    def calls(entries, indent):
        for name, args, flags in entries:
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::ASGlobalCue_[A-Za-z][A-Za-z0-9_]*", name):
                raise ValueError("Invalid native fallback cue identifier")
            if any(not re.fullmatch(r"ASGameVar_[A-Za-z][A-Za-z0-9_]*", arg) for arg in args):
                raise ValueError("Invalid native fallback cue input")
            yield indent + _cue_start(name, args, flags) + "\n"

    by_verb = {}
    for verb, name, args, flags in filtered_cues:
        if (not isinstance(verb, str)
                or verb not in FALLBACK_GAME_VERBS and not CUSTOM_VERB_ID.fullmatch(verb)):
            raise ValueError("Für die Rückmeldung ein Spielverb mit Ersatzreaktion wählen.")
        by_verb.setdefault(verb, []).append((name, args, flags))
    specific = []
    for verb, entries in by_verb.items():
        specific.extend((f"            if(vrb == {verb}) {{\n", *calls(entries, "                "),
                         "                return;\n", "            }\n"))
    generic = (*calls(cues, "            "), "            return;\n") if cues else ()
    reaction = ("        if(vrb != WalkTo && vrb != PickUp"
                " && !((vrb == Open || vrb == Close) && objA > 0xF && objA is Openable)) {\n"
                + "".join((*specific, *generic)) + "        }\n")
    return source.replace(marker, marker + reaction, 1)


def inject_scene_boundary_cues(source: str, beginning, ending) -> str:
    """Wrap the existing input hooks instead of replacing their behavior."""
    if not beginning and not ending:
        return source
    main = "    script main (int bootParam) {\n"
    if source.count(main) != 1:
        raise ValueError("Unexpected upstream cutscene hook layout")
    wrappers = []
    for phase, cues in (("START", beginning), ("END", ending)):
        if not cues:
            continue
        hook = f"cutscene{phase.title()}"
        slot = f"VAR_CUTSCENE_{phase}_SCRIPT"
        wrapper = f"ASScene{phase.title()}"
        binding = f"{slot} = {hook};"
        if (source.count(binding) != 1 or source.count(f"script {hook}(int type)") != 1
                or wrapper in source):
            raise ValueError(f"Unexpected upstream cutscene hook: {hook}")
        calls = []
        for name, args, flags in cues:
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::ASGlobalCue_[A-Za-z][A-Za-z0-9_]*", name):
                raise ValueError("Invalid native cutscene cue identifier")
            if any(not re.fullmatch(r"ASGameVar_[A-Za-z][A-Za-z0-9_]*", arg) for arg in args):
                raise ValueError("Invalid native cutscene cue input")
            calls.append("        " + _cue_start(name, args, flags))
        wrappers.append(f"    script {wrapper}(int type) {{\n        {hook}(type);\n"
                        + "\n".join(calls) + "\n    }\n\n")
        source = source.replace(binding, f"{slot} = {wrapper};", 1)
    return source.replace(main, "".join(wrappers) + main, 1)


def inject_authored_scene_control_hooks(source: str) -> str:
    """Let opted-in scenes balance input/cursor themselves, not Road's hooks."""
    for name in ("cutsceneStart", "cutsceneEnd"):
        marker = f"    script {name}(int type) {{\n"
        if source.count(marker) != 1:
            raise ValueError(f"Unexpected upstream scene control hook: {name}")
        source = source.replace(marker, marker + f"        if(type == {_AUTHORED_SCENE_CONTROLS}) return;\n")
    return source


def inject_direct_dialogue_input(source: str, rooms):
    """Treat visible list rows as dialogue controls, not sentence targets."""
    routes, symbols, scrolling = [], set(), []
    for room in rooms:
        options = [choice.object_id for rule in room.talk_rules if rule.direct_selection
                   for stage in (rule, *rule.stages) for choice in stage.choices]
        if not options:
            continue
        references = [f"{room.name}::{name}" for name in options]
        for declaration in (f"room {room.name};", *(f"object {name};" for name in references)):
            if declaration not in source.splitlines():
                symbols.add(declaration)
        ids = ",".join(references)
        routes.append(f"(VAR_ROOM == {room.name} && isAnyOf(OBJECT,[{ids}]))")
        if room.geometry.room_width > room.geometry.viewport_width:
            scrolling.append(f"        if(VAR_ROOM == {room.name}) {{\n"
                             + "".join(direct_dialogue_scroll_code(
                                 room, name, "            ", reference=f"{room.name}::{name}", visible_only=True)
                                 for name in dict.fromkeys(options))
                             + "        }\n")
    if routes:
        marker = "        // look who own the object\n        owner = getObjectOwner(objA);"
        watch = "                setCurrentVerb(SntcLine);\n                redrawVerb();"
        reset = "        selVerb = vrb;\n        setCurrentVerb(SntcLine);\n        redrawVerb();"
        caption = re.search(r'        setCurrentVerb\(SntcLine\);\n        initVerb\(\);\n'
                            r'        setVerbName\(([^\n]+)\);', source)
        if any(source.count(hook) != 1 for hook in (marker, watch, reset)) or caption is None:
            raise ValueError("Unexpected upstream direct dialogue input hook")
        normal = f"setVerbName({caption.group(1)});"
        # References are private to the bootstrap translation unit.  Use the
        # same predicate for presentation and dispatch, but still require a
        # genuinely visible row before starting its native object verb.
        scope = "room ResRoom {"
        if source.count(scope) != 1:
            raise ValueError("Missing native input script scope")
        source = source.replace(scope, "\n".join(sorted(symbols)) + "\n" + scope, 1)
        # SCUMM scripts do not return expression results. Generate the same
        # native predicate with each handler's local object variable.
        predicate = " || ".join(routes)
        hover_answer = predicate.replace("OBJECT", "obj")
        clicked_answer = predicate.replace("OBJECT", "objA")
        # Suppress the internal object name on hover, including a queued
        # dialogue choice while the reply is being spoken.
        source = source.replace(watch, "                setCurrentVerb(SntcLine);\n"
                                f"                if({hover_answer}) setVerbName(\"\");\n"
                                f"                else {normal}\n"
                                "                redrawVerb();", 1)
        source = source.replace(reset, reset.replace("        redrawVerb();", f"        {normal}\n        redrawVerb();"), 1)
        route = (f"        if(({clicked_answer}) && getObjectState(objA) == 1) {{\n"
                 "            resetSntc(0);\n"
                 "            setCurrentVerb(SntcLine);\n"
                 '            setVerbName("");\n'
                 "            redrawVerb();\n"
                 "            startObject(2,objA,TalkTo,[TalkTo,objA,0]);\n"
                 "            do breakScript() until(cursorOn);\n"
                 "            resetSntc(0);\n"
                 "            return;\n"
                 "        }\n")
        source = source.replace(marker, route + marker, 1)
        if scrolling:
            main = "    script main (int bootParam) {\n"
            registration = "        VAR_INVENTORY_SCRIPT = inventoryHandler;\n"
            if (source.count(main) != 1 or source.count(registration) != 1
                    or "VAR_CAMERA_SCRIPT =" in source):
                raise ValueError("Unexpected upstream direct dialogue camera callback")
            callback = "    script ASDialogueScroll() {\n" + "".join(scrolling) + "    }\n\n"
            # The stock engine publishes VAR_CAMERA_POS_X while the callback is
            # installed, allowing both initial placement and live camera updates.
            source = source.replace(main, callback + main, 1)
            source = source.replace(registration, registration + "        VAR_CAMERA_SCRIPT = ASDialogueScroll;\n", 1)
    return source


def retarget_upstream_bootstrap(source: str, room_name: str, *,
                                game_start_cues: tuple[str, ...] = ()) -> str:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", room_name):
        raise ValueError("Invalid room identifier")
    # ScummVM v4+ rejects native saves when VAR_MAINMENU_KEY is disabled.
    # The actual upstream example initializes it to 319 in main(). Keep
    # that invariant when adapting a full upstream script for the fixture.
    if "script main (int bootParam)" in source and source.count("VAR_MAINMENU_KEY = 319;") != 1:
        raise ValueError("Upstream SCUMM main-menu save gate initialization changed")
    original = (
        "room Road;",
        "loadRoom(Road);",
        "lockRoom(Road);",
        "startRoom(Road);",
    )
    for expression in original:
        if source.count(expression) != 1:
            raise ValueError(f"Unexpected upstream bootstrap layout: {expression}")
    for expression in original:
        source = source.replace(expression, expression.replace("Road", room_name))
    # Road's 0x0005 inverse iris is the nine-iteration V1/V2 table in
    # ScummVM gfx.cpp: with a 144-pixel v6 playfield it omits the last
    # eight rows on room return. Use the already verified v6 pixel
    # dissolve as the default. Explicit author-set effects still override it.
    source = source.replace("screenEffect(0x0005);", "screenEffect(0x0080);", 1)
    return inject_game_start_cues(source, room_name, tuple((cue, (), 0) for cue in game_start_cues))


def _cue_start(name: str, arguments: tuple[str, ...], flags: int) -> str:
    values = ",".join(arguments)
    call = f"startScript({flags},{name},[{values}]);" if flags else f"{name}({values});"
    # Bit 2 preserves existing slots; the default must not replace them.
    return call if flags & 2 else f"if (!isScriptRunning({name})) {call}"


def inject_starting_inventory(source: str, header: str, room_name: str, items, actor_owners=()):
    if not items:
        return source, header
    start = f"startRoom({room_name});"
    if source.count(start) != 1:
        raise ValueError("Der Spielstart für das Startinventar ist nicht eindeutig.")
    calls = []
    owners = dict(actor_owners)
    for item in items:
        room, _ = item.split("::")
        declaration = f"room {room};"
        if declaration not in header.splitlines():
            header += "\n" + declaration
        header += f"\nobject {item};\n"
        # Pickup supplies the native inventory resource; like a room pickup,
        # clear the room image before that room can be entered.
        calls.append(f"pickupObject({item},{room});\n        setObjectState({item},0);\n        ")
        # The pickup copies the inventory resource; native owner assignment
        # then moves that same resource before the hero can interact with it.
        if owner := owners.get(item):
            calls.append(f"setObjectOwner({item},{owner});\n        ")
    return source.replace(start, "".join(calls) + start, 1), header


def inject_game_start_cues(source: str, room_name: str, cues: tuple[tuple[str, tuple[str, ...], int], ...]) -> str:
    if not cues:
        return source
    start = f"startRoom({room_name});"
    if source.count(start) != 1:
        raise ValueError("Missing game-start room transition")
    calls = []
    for cue, arguments, flags in cues:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::ASGlobalCue_[A-Za-z][A-Za-z0-9_]*", cue):
            raise ValueError("Invalid game-start cue identifier")
        if any(not re.fullmatch(r"ASGameVar_[A-Za-z][A-Za-z0-9_]*", arg) for arg in arguments):
            raise ValueError("Invalid game-start cue input")
        calls.append("\n        " + _cue_start(cue, arguments, flags))
    return source.replace(start, start + "".join(calls), 1)


def inject_inventory_cues(source: str, header: str, room_name: str,
                          cues: tuple[tuple[str, tuple[str, ...], int], ...], *,
                          item_filters: dict[str, str] | None = None) -> tuple[str, str]:
    targets = item_filters or {}
    if set(targets) - {name for name, _, _ in cues}:
        raise ValueError("Unknown native Inventory cue filter")
    if not cues:
        return source, header
    handler = "    script inventoryHandler(int obj) {\n        int i, count;\n"
    start = f"startRoom({room_name});"
    ready, dispatch = "ASInventoryCuesReady", "ASDispatchInventoryCues"
    if (source.count(handler) != 1 or source.count(start) != 1
            or any(name in source or name in header for name in (ready, dispatch))):
        raise ValueError("Unexpected native Inventory handler layout")
    calls = []
    matched = {}
    for name, args, flags in cues:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::ASGlobalCue_[A-Za-z][A-Za-z0-9_]*", name):
            raise ValueError("Invalid native Inventory cue identifier")
        if any(not re.fullmatch(r"ASGameVar_[A-Za-z][A-Za-z0-9_]*", arg) for arg in args):
            raise ValueError("Invalid native Inventory cue input")
        action = "        " + _cue_start(name, args, flags)
        if name in targets:
            item = targets[name]
            if not isinstance(item, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::[A-Za-z][A-Za-z0-9_]*", item):
                raise ValueError("Invalid native Inventory cue object")
            matched.setdefault(item, []).append(action)
        else:
            calls.append(action)

    def deferred(script, actions):
        return f"    script {script}() {{\n        breakScript();\n" + "\n".join(actions) + "\n    }\n\n"

    def start_deferred(script, test):
        return (f"        if ({ready} && {test} && !isScriptRunning({script}))\n"
                f"            startScript(1,{script},[]);\n")

    # The handler redraw overwrites obj. Bind each distinct target to its own
    # deferred script before that redraw; different items in the same engine
    # update cannot overwrite each other's activation.
    callback = deferred(dispatch, calls) if calls else ""
    notify = start_deferred(dispatch, "obj > 0") if calls else ""
    for index, (item, actions) in enumerate(matched.items(), 1):
        script = f"{dispatch}{index}"
        for declaration in (f"room {item.split('::')[0]};", f"object {item};"):
            if declaration not in header.splitlines():
                header += "\n" + declaration
        callback += deferred(script, actions)
        notify += start_deferred(script, f"obj == {item}")
    source = source.replace(handler, callback + handler + notify, 1)
    source = source.replace(start, f"{ready} = 1;\n        {start}", 1)
    return source, header + f"\nint {ready};\n"


def inject_save_load_cues(source: str, before, after) -> str:
    """Bind the existing classic v6 callbacks without replacing the save UI."""
    if not before and not after:
        return source
    main = "    script main (int bootParam) {\n"
    registrations = "        VAR_INVENTORY_SCRIPT = inventoryHandler;\n"
    slots = (("VAR_GUI_ENTRY_SCRIPT", "ASBeforeSaveLoad", before),
             ("VAR_GUI_EXIT_SCRIPT", "ASAfterSaveLoad", after))
    if (source.count(main) != 1 or source.count(registrations) != 1
            or any(slot in source or callback in source for slot, callback, cues in slots if cues)):
        raise ValueError("Unexpected native save/load callback layout")
    callbacks, bindings = [], []
    for slot, callback, cues in slots:
        if not cues:
            continue
        calls = []
        for name, args, flags in cues:
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*::ASGlobalCue_[A-Za-z][A-Za-z0-9_]*", name):
                raise ValueError("Invalid native save/load cue identifier")
            if any(not re.fullmatch(r"ASGameVar_[A-Za-z][A-Za-z0-9_]*", arg) for arg in args):
                raise ValueError("Invalid native save/load cue input")
            calls.append("        " + _cue_start(name, args, flags))
        callbacks.append(f"    script {callback}() {{\n" + "\n".join(calls) + "\n    }\n\n")
        bindings.append(f"        {slot} = {callback};\n")
    return (source.replace(main, "".join(callbacks) + main, 1)
            .replace(registrations, registrations + "".join(bindings), 1))


def inject_inventory_objects(source: str, icon_ids: tuple[str, ...],
                             *, layout: tuple[int, int] = DEFAULT_INVENTORY_LAYOUT) -> str:
    """Extend external example's ResRoom with data-driven inventory icons."""
    marker = "    // the inventory icons\n"
    if source.count(marker) != 1:
        raise ValueError("Unexpected upstream inventory layout")
    if len(icon_ids) != len(set(icon_ids)):
        raise ValueError("Duplicate inventory icon identifier")
    for icon_id in icon_ids:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", icon_id):
            raise ValueError("Invalid inventory icon identifier")
    definitions = "".join(
        f'    object {icon_id}Icon {{\n'
        '        x = 0;\n        w = 40;\n        h = 16;\n'
        f'        name = "{icon_id}";\n'
        f'        states = {{ {{ 0, 0, "Inv_{icon_id}.bmp" }} }};\n'
        '        state = 1;\n    }\n'
        for icon_id in icon_ids
    )
    source = source.replace(marker, marker + definitions, 1)
    columns, rows = inventory_layout(layout)
    page_size = columns * rows
    if (columns, rows) != DEFAULT_INVENTORY_LAYOUT:
        slot_loop = "for(i = 0 ; i < 8 ; i++)"
        markers = (
            ("l < 2 ; l++)", f"l < {rows} ; l++)"),
            ("c < 4 ; c++, vrb++)", f"c < {columns} ; c++, vrb++)"),
            (slot_loop, f"for(i = 0 ; i < {page_size} ; i++)"),
            ("dimInt(invObj,8);", f"dimInt(invObj,{page_size});"),
            ("obj <= invSlot7", f"obj <= invSlot{page_size - 1}"),
        )
        if any(source.count(old) != (2 if old == slot_loop else 1) for old, _ in markers):
            raise ValueError("Unexpected upstream inventory grid")
        for old, new in markers:
            source = source.replace(old, new)
    if len(icon_ids) <= page_size:
        return source

    # Enable the existing arrows when the game can fill another page.
    global_marker = "int* invObj;\n"
    inventory_marker = "    script inventoryHandler(int obj) {\n        int i, count;\n"
    lookup_marker = "findInventory(hero,i+1)"
    count_marker = "if(i < count)"
    mouse_marker = "findInventory(VAR_EGO,obj-invSlot0+1)"
    input_marker = "        // A verb was clicked\n"
    if any(source.count(marker) != 1 for marker in
           (global_marker, inventory_marker, lookup_marker, count_marker, mouse_marker, input_marker)):
        raise ValueError("Unexpected upstream inventory paging layout")
    source = source.replace(global_marker, global_marker + "int inventoryPage;\n", 1)
    source = source.replace(inventory_marker,
                            inventory_marker +
                            f"        if(inventoryPage * {page_size} >= getInventoryCount(hero)) inventoryPage = 0;\n", 1)
    source = source.replace(lookup_marker, f"findInventory(hero,inventoryPage*{page_size}+i+1)", 1)
    source = source.replace(count_marker, f"if(inventoryPage*{page_size}+i < count)", 1)
    source = source.replace(mouse_marker, f"findInventory(VAR_EGO,inventoryPage*{page_size}+obj-invSlot0+1)", 1)
    source = source.replace(input_marker,
                            "        if(cmd == invUp || cmd == invDown) {\n"
                            "            if(cmd == invUp && inventoryPage > 0) inventoryPage--;\n"
                            f"            if(cmd == invDown && (inventoryPage + 1) * {page_size} < getInventoryCount(hero)) inventoryPage++;\n"
                            "            inventoryHandler(0);\n"
                            "            return;\n"
                            "        }\n" + input_marker, 1)
    # ScummC resolves script symbols while parsing, so the arrow dispatcher
    # must be preceded by the full inventory handler and its icon helper.
    helper_marker = "    script setInventoryIcon(int icon, int slot) {\n"
    dialog_marker = "    //\n    // Dialogs stuff\n"
    handler_marker = "    script inputHandler(int area,int cmd, int btn) {\n"
    if any(source.count(marker) != 1 for marker in
           (helper_marker, dialog_marker, handler_marker)):
        raise ValueError("Unexpected upstream inventory script ordering")
    helper_start = source.index(helper_marker)
    helper_end = source.index(dialog_marker, helper_start)
    input_start = source.index(handler_marker)
    if not input_start < helper_start < helper_end:
        raise ValueError("Unexpected upstream inventory script ordering")
    helper_scripts = source[helper_start:helper_end]
    source = source[:helper_start] + source[helper_end:]
    source = source[:input_start] + helper_scripts + source[input_start:]
    return source


def inject_multilingual_charset(source: str) -> str:
    """Use a verified custom CHAR for dialogue; preserve GUI font slot one.

    The upstream Road example has two text fonts and switches between them
    with initCharset(). Both must use the same byte-to-glyph mapping.
    """
    for original in ('chset chtest = "vera.char";',
                     'chset dialogCharset = "vera-small.char";'):
        if source.count(original) != 1:
            raise ValueError(f"Unexpected upstream charset layout: {original}")
        source = source.replace(original,
                                original.split(' = ')[0] + ' = "multilingual-font.char";', 1)
    return source


def inject_language_keys(source: str, header: str, catalog) -> tuple[str, str]:
    """Add an in-game keyboard language probe using one global SCUMM variable.

    Keys 1..9 choose a language and display the same translated sample line.
    This probes actual byte rendering, not yet localization of story objects.
    """
    from .localization import charset_plan, encode_scumm_literal, validate_catalog

    validate_catalog(catalog)
    if any(len(lang) != 2 for lang in catalog.languages):
        raise ValueError("Keyboard language probe requires two-letter languages")
    if not catalog.lines:
        raise ValueError("Language selector requires at least one translated line")
    declaration = "int GameLanguage;\n"
    header_marker = "// Dialog string list"
    switch_marker = "script keyboardHandler(int key) {\n        switch(key) {"
    init_marker = "        setupActors();"
    for body, marker in ((header, header_marker),
                         (source, switch_marker), (source, init_marker)):
        if body.count(marker) != 1:
            raise ValueError(f"Unexpected upstream language selector layout: {marker}")
    header = header.replace(header_marker, declaration + header_marker, 1)
    sample = catalog.lines[0]
    plan = charset_plan(catalog)
    lines = []
    # The visual picker owns the full catalog; number keys are shortcuts.
    for index, language in enumerate(catalog.languages[:9], 1):
        code = int.from_bytes(language.encode("ascii"), "big")
        value = dict(sample.translations)[language]
        lines.extend((f"        case '{index}':",
                      f"            GameLanguage = {code};",
                      f"            egoSay({encode_scumm_literal(value, plan)});",
                      "            break;"))
    source = source.replace(switch_marker, switch_marker + "\n" + "\n".join(lines), 1)
    initial = int.from_bytes(catalog.source_language.encode("ascii"), "big")
    source = source.replace(init_marker, f"        GameLanguage = {initial};\n" + init_marker, 1)
    return source, header



def inject_language_room_probe(source: str, destination: str, catalog) -> str:
    """Add opt-in test keys: room 0, language 6, save-gate state 7.

    This is only for the runtime fixture, never for regular game controls.
    The source must already contain the language keyboard selector.
    """
    from .localization import scumm_language_dispatch, validate_catalog

    validate_catalog(catalog)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", destination):
        raise ValueError("Invalid language probe destination")
    marker = "script keyboardHandler(int key) {\n        switch(key) {"
    if source.count(marker) != 1:
        raise ValueError("Missing language keyboard handler")
    if any(source.count(f"case '{key}':") for key in ("0", "6", "7")):
        raise ValueError("Language probe keys already reserved")
    if not catalog.lines:
        raise ValueError("Language probe needs a translated line")
    # After the room transition, choose a line that differs from the new
    # room's entry goal. Reprinting the goal produced identical screenshots
    # and could not establish whether the keyboard handler ran at all.
    probe_id = next((line.id for line in catalog.lines
                     if line.id.endswith(".object.key.label")), catalog.lines[0].id)
    dispatch = scumm_language_dispatch(catalog, probe_id)
    branches = "".join("            " + line + "\n" for line in dispatch.splitlines())
    probe = (
        "\n        case '0':\n"
        f"            startRoom({destination});\n"
        "            break;\n"
        "        case '6':\n"
        + branches
        + "            break;\n"
        "        case '7':\n"
        "            if (VAR_MAINMENU_KEY == 0) egoSay(\"Menu key disabled\");\n"
        "            else egoSay(\"Menu key enabled\");\n"
        "            break;"
    )
    source = source.replace(marker, marker + probe, 1)
    return f"room {destination};\n" + source


def _paged_language_verbs(verbs, initial):
    # Reuse the same five native verb slots on every page, including the
    # last: invisible options are turned off rather than left clickable.
    page_size = SCREEN_LANGUAGE_GUI_MAX - 1
    slots = [f"LanguageSlot{i}" for i in range(page_size)]
    controls = slots + ["LanguageNext"]
    pages = [verbs[i:i + page_size] for i in range(0, len(verbs), page_size)]
    page_for = {code: index for index, page in enumerate(pages) for _, _, code in page}
    declarations = f"int LanguagePage;\n" + "".join(
        f"verb {control} @ {120 + index};\n" for index, control in enumerate(controls))
    setup = f"        LanguagePage = {page_for[initial]};\n" + "".join(
        f"        setCurrentVerb({control});\n"
        "        initVerb();\n"
        f"        setVerbXY({10 + index * 26},{LANGUAGE_VERB_ROW});\n"
        "        setVerbColor(VERB_COLOR);\n"
        "        setVerbHiColor(VERB_HI_COLOR);\n"
        for index, control in enumerate(controls)
    ) + '        setVerbName(">");\n'

    refresh = "        switch(LanguagePage) {\n"
    clicks = (
        "        if(cmd == LanguageNext) {\n"
        f"            if(LanguagePage == {len(pages) - 1}) LanguagePage = 0;\n"
        "            else LanguagePage++;\n"
        "            refreshLanguageVerbs();\n"
        "            return;\n"
        "        }\n"
        "        switch(LanguagePage) {\n"
    )
    for index, page in enumerate(pages):
        refresh += f"        case {index}:\n"
        clicks += f"        case {index}:\n"
        for i, control in enumerate(slots):
            refresh += f"            setCurrentVerb({control});\n"
            if i < len(page):
                _, language, code = page[i]
                refresh += (
                    f'            setVerbName("{language.upper()}");\n'
                    f"            if(GameLanguage == {code}) setVerbColor(VERB_HI_COLOR);\n"
                    "            else setVerbColor(VERB_COLOR);\n"
                    "            if(verbsOn) setVerbOn();\n"
                    "            else setVerbOff();\n"
                )
                clicks += (
                    f"            if(cmd == {control}) {{\n"
                    f"                GameLanguage = {code};\n"
                    "                refreshLanguageVerbs();\n"
                    "                return;\n"
                    "            }\n"
                )
            else:
                refresh += "            setVerbOff();\n"
            refresh += "            redrawVerb();\n"
        refresh += "            break;\n"
        clicks += "            break;\n"
    refresh += (
        "        }\n"
        "        setCurrentVerb(LanguageNext);\n"
        "        if(verbsOn) setVerbOn();\n"
        "        else setVerbOff();\n"
        "        redrawVerb();\n"
    )
    return declarations, setup, refresh, clicks + "        }\n", page_for


def inject_screen_language_verbs(source: str, header: str, catalog) -> tuple[str, str]:
    """Add screen-fixed language verbs to ScummC's shared bottom GUI.

    Unlike room objects these verbs are positioned in the permanent verb
    interface and remain reachable when the camera scrolls. The adapter is
    deliberately tied to the validated upstream road bootstrap markers.
    """
    from .localization import validate_catalog

    validate_catalog(catalog)
    paged = len(catalog.languages) > SCREEN_LANGUAGE_GUI_MAX
    verbs = [(f"Language{language.title()}", language,
              int.from_bytes(language.encode("ascii"), "big"))
             for language in catalog.languages]
    markers = (
        (header, "// The inventory arrows\n"),
        (source, "        dimInt(invObj,8);\n"),
        (source, "    // turn on all the verb for the interface"),
        (source, "        verbsOn = !!show;\n"),
        (source, "        // A verb was clicked\n"),
        (source, "        setupVerbs();\n"),
        (source, "                altVerb = alt;\n"),
    )
    if any(body.count(marker) != 1 for body, marker in markers):
        raise ValueError("Unexpected upstream screen-language GUI layout")
    if paged:
        initial = int.from_bytes(catalog.source_language.encode("ascii"), "big")
        declarations, setup, refresh, clicks, page_for = _paged_language_verbs(verbs, initial)
        toggle = "        verbsOn = !!show;\n        refreshLanguageVerbs();\n"
    else:
        declarations = "".join(f"verb {name} @ {120 + index};\n"
                               for index, (name, _language, _code) in enumerate(verbs))
        setup = "".join(
            f"        setCurrentVerb({name});\n"
            "        initVerb();\n"
            f'        setVerbName("{language.upper()}");\n'
            f"        setVerbXY({10 + index * 26},{LANGUAGE_VERB_ROW});\n"
            "        setVerbColor(VERB_COLOR);\n"
            "        setVerbHiColor(VERB_HI_COLOR);\n"
            for index, (name, language, _code) in enumerate(verbs))
        refresh = "".join(
            f"        setCurrentVerb({name});\n"
            f"        if(GameLanguage == {code}) setVerbColor(VERB_HI_COLOR);\n"
            "        else setVerbColor(VERB_COLOR);\n"
            "        redrawVerb();\n"
            for name, _language, code in verbs)
        toggle = "".join(
            f"        setCurrentVerb({name});\n"
            "        if(show) setVerbOn();\n"
            "        else setVerbOff();\n"
            "        redrawVerb();\n"
            for name, _language, _code in verbs) + "        verbsOn = !!show;\n"
        clicks = "".join(
            f"        if(cmd == {name}) {{\n"
            f"            GameLanguage = {code};\n"
            "            refreshLanguageVerbs();\n"
            "            return;\n"
            "        }\n"
            for name, _language, code in verbs)
    header = header.replace("// The inventory arrows\n", declarations + "// The inventory arrows\n", 1)
    source = source.replace("        dimInt(invObj,8);\n", "        dimInt(invObj,8);\n" + setup, 1)
    source = source.replace("    // turn on all the verb for the interface",
                            "    script refreshLanguageVerbs() {\n" + refresh + "    }\n\n"
                            "    // turn on all the verb for the interface", 1)
    source = source.replace("        verbsOn = !!show;\n", toggle, 1)
    source = source.replace("        // A verb was clicked\n",
                            clicks + "        // A verb was clicked\n", 1)
    source = source.replace("        setupVerbs();\n",
                            "        setupVerbs();\n        refreshLanguageVerbs();\n", 1)
    # The upstream mouse watcher redraws adjacent verbs on hotspot changes.
    # Their erased font box can include the first rows of the language labels.
    source = source.replace("                altVerb = alt;\n",
                            "                altVerb = alt;\n"
                            "                if(verbsOn) refreshLanguageVerbs();\n", 1)
    for _name, _language, code in verbs[:9]:
        marker = f"            GameLanguage = {code};\n            egoSay("
        if source.count(marker) != 1:
            raise ValueError("Unexpected keyboard branch for screen-language GUI")
        source = source.replace(marker,
                                f"            GameLanguage = {code};\n"
                                + (f"            LanguagePage = {page_for[code]};\n" if paged else "")
                                + "            refreshLanguageVerbs();\n            egoSay(", 1)
    return source, header


def inject_inventory_declarations(header: str, icon_ids: tuple[str, ...]) -> str:
    marker = "    // Inventory objects\n"
    if header.count(marker) != 1:
        raise ValueError("Unexpected upstream inventory header layout")
    for icon_id in icon_ids:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", icon_id):
            raise ValueError("Invalid inventory icon identifier")
    return header.replace(marker, marker + "".join(f"    object {icon_id}Icon;\n" for icon_id in icon_ids), 1)


def inject_actor_bindings(source: str, header: str, actors, costumes, room_names: tuple[str, ...],
                          ego_costume: str | None = None,
                          unboxed_rooms: tuple[str, ...] = (), *, runtime_costumes=(), room_cues=()) -> tuple[str, str]:
    """Bind authored Actors through native ScummC symbols and ResRoom setup.

    This adapter targets the verified upstream Road bootstrap. The project
    model itself does not depend on its layout or reserved `hero` symbol.
    """
    cost_marker = '    cost egoCost = "devil.cost";\n'
    if ego_costume is not None:
        hero_marker = "        setCurrentActor(hero);\n        initActor();\n        setActorCostume(egoCost);\n"
        if source.count(cost_marker) != 1 or source.count(hero_marker) != 1:
            raise ValueError("Unexpected upstream player costume setup")
        replacement = f'    cost egoCost = "{ego_costume}.cost";\n'
        source = source.replace(cost_marker, replacement, 1)
        cost_marker = replacement
        # Explicit ScummC @ indices are animation numbers, not directional
        # offsets. Bind the hero's native frame roles before loading the COST
        # so the same resource can still serve NPCs with explicit actions.
        costume = next(item for item in costumes if item.name == ego_costume)
        frames = {item.name: item.index for item in costume.animations}
        roles = (("Init", frames["init"] if frames["init"] is not None else 1),
                 ("Walk", frames["walk"] if frames["walk"] is not None else 2),
                 ("Stand", frames["stand"] if frames["stand"] is not None else 3))
        bindings = "".join(f"        setActor{role}Frame({index});\n" for role, index in roles)
        bindings += f'        setActorTalkFrame({frames["talk_start"]}, {frames["talk_stop"]});\n'
        source = source.replace(hero_marker, hero_marker.replace(
            "        setActorCostume(egoCost);\n", bindings + "        setActorCostume(egoCost);\n"), 1)
    needed = {actor.costume for actor in actors} | set(runtime_costumes)
    if needed and source.count(cost_marker) != 1:
        raise ValueError("Missing native costume definitions in ResRoom")
    if runtime_costumes:
        marker = "room ResRoom {\n"
        if header.count(marker) != 1:
            raise ValueError("Missing native costume declarations in ResRoom")
        header = header.replace(marker, marker + "".join(
            f"    cost {name}Cost;\n" for name in sorted(runtime_costumes)), 1)
    definitions = ''.join(
        f'    cost {name}Cost = "{name}.cost";\n' for name in sorted(needed))
    source = source.replace(cost_marker, cost_marker + definitions, 1)
    if not actors:
        return source, header
    if any(actor.id == "hero" for actor in actors):
        raise ValueError("Road fixture reserves the hero Actor; independent player bootstrap is pending")
    header_marker = "// define an actor for our hero\n"
    setup_marker = "        // set VAR_EGO so we can use the *Ego* functions\n"
    if any(text.count(marker) != 1 for text, marker in
           ((header, header_marker), (source, cost_marker), (source, setup_marker))):
        raise ValueError("Unexpected upstream Actor bootstrap layout")
    # The source declares the starting room; other destinations must also be
    # known by symbol to putActorAt before the player enters those rooms.
    main_room = 'room ' + room_names[0] + ';\n'
    if source.count(main_room) != 1:
        raise ValueError("Upstream start room declaration changed")
    source = source.replace(main_room, main_room + ''.join(
        f'room {name};\n' for name in room_names[1:]), 1)
    header = header.replace(header_marker, header_marker + ''.join(
        f'actor {actor.id};\n' for actor in actors), 1)
    # The external Road hero setup explicitly initializes its animation
    # speed to 2. Apply the same fixture default to newly authored Actors;
    # this is not a claimed native speed limit or a domain-level constant.
    road_initial_animation_speed = 2
    setup = []
    costumes_by_name = {costume.name: costume for costume in costumes}
    for actor in actors:
        setup.extend((f"        setCurrentActor({actor.id});\n",
                      "        initActor();\n"))
        if sound_setup := costume_sound_table(actor.costume_sounds, symbol=actor_costume_sound_symbol):
            setup.append(f"        {sound_setup}\n")
        # Imported NPC costumes use the same explicit native frame roles as
        # imported Ego costumes. Default slots 1..5 do not address these
        # animations. A static NPC without an init role initializes in stand.
        frames = {animation.name: animation.index
                  for animation in costumes_by_name[actor.costume].animations}
        init = frames.get("init", frames.get("stand"))
        for role, index in (("Init", init), ("Walk", frames.get("walk")),
                            ("Stand", frames.get("stand"))):
            if index is not None:
                setup.append(f"        setActor{role}Frame({index});\n")
        if frames.get("talk_start") is not None or frames.get("talk_stop") is not None:
            start = frames.get("talk_start")
            stop = frames.get("talk_stop")
            setup.append(f"        setActorTalkFrame({start if start is not None else 4}, "
                         f"{stop if stop is not None else 5});\n")
        setup.extend((f"        setActorCostume({actor.costume}Cost);\n",
                      f"        setActorAnimSpeed({road_initial_animation_speed});\n"))
        if actor.display_name is not None:
            setup.append(f'        setActorName("{actor.display_name}");\n')
        # The interpreter adjusts positions when actors first become visible,
        # before the room entry script. Match Ego's boxless-room placement.
        if actor.room in unboxed_rooms:
            setup.append("        setActorIgnoreBoxes();\n")
        setup.extend((f"        putActorAt({actor.id}, {actor.x}, {actor.y}, {actor.room});\n",
                      f"        setActorDirection({actor_facing_angle(actor.direction)});\n",
                      "        setActorStanding();\n"))
        if actor.initial_zclip:
            setup.append(f"        setActorZClip({actor.initial_zclip});\n")
        if actor.talk_cue is not None:
            setup.append(f"        setActorTalkScript(ASTalk_{actor.id});\n")
        if actor.walk_cue is not None:
            setup.append(f"        setActorWalkScript(ASWalk_{actor.id});\n")
    callbacks = {actor.id: actor.talk_cue for actor in actors if actor.talk_cue is not None}
    walk_callbacks = {actor.id: actor.walk_cue for actor in actors if actor.walk_cue is not None}
    if callbacks or walk_callbacks:
        from .scumm_project import game_variable_symbol, global_cue_symbol, room_cue_inputs
        cues = {cue.id: cue for cue in room_cues if cue.scope == "game"}
        # The v6 callback replaces the engine's frame selection. Explicit
        # animateActor operands 244..255 are chore commands, not frames.
        # For those costume roles use the native talk-start/stop redirects.
        reserved_roles = {name: {a.name: a.index for a in costumes_by_name[name].animations
                                 if a.name in ("talk_start", "talk_stop")
                                 and a.index is not None and a.index >= 244}
                          for name in sorted(needed)}
        animate = "        animateActor(ASTalkActor, ASTalkFrame);\n"
        if any(reserved_roles.values()):
            starts = [f"(getActorCostume(ASTalkActor) == {name}Cost && ASTalkFrame == {roles['talk_start']})"
                      for name, roles in reserved_roles.items() if "talk_start" in roles]
            animate = ("        if (ASTalkFrame < 244) animateActor(ASTalkActor, ASTalkFrame);\n"
                       + ("        else if (" + " || ".join(starts) + ") animateActor(ASTalkActor, 59);\n"
                          if starts else "")
                       + "        else animateActor(ASTalkActor, 60);\n")
        wrappers = []
        for actor_id, ref in callbacks.items():
            cue = cues[ref]
            args = tuple(game_variable_symbol(value) for value in room_cue_inputs(cue))
            wrappers.append(f"    script ASTalk_{actor_id}(int ASTalkActor, int ASTalkFrame) {{\n"
                            + animate + "        " + _cue_start(global_cue_symbol(cue), args,
                                                                  cue.native_start_flags) + "\n    }\n")
        for actor_id, ref in walk_callbacks.items():
            cue = cues[ref]
            args = tuple(game_variable_symbol(value) for value in room_cue_inputs(cue))
            # Chores 248..251 turn immediately without stopping the current walk.
            facing = "".join(f"        if (ASWalkAngle == {angle}) animateActor(ASWalkActor, {chore});\n"
                             for angle, chore in ((270, 248), (90, 249), (180, 250), (0, 251)))
            wrappers.append(f"    script ASWalk_{actor_id}(int ASWalkActor, int ASWalkCommand, int ASWalkAngle) {{\n"
                            + facing + "        animateActor(ASWalkActor, 57);\n        "
                            + _cue_start(global_cue_symbol(cue), args, cue.native_start_flags) + "\n    }\n")
        start = "    script setupActors() {"
        if source.count(start) != 1:
            raise ValueError("Missing native setup for actor behavior")
        source = source.replace(start, "".join(wrappers) + start, 1)
    source = source.replace(setup_marker, ''.join(setup) + setup_marker, 1)
    return source, header


def inject_actor_room_zclip(source: str, room_name: str, actors) -> str:
    """Restore opted-in Actor clipping through the native room entry script."""
    active = [actor for actor in actors
              if actor.room == room_name and actor.reset_zclip_on_room_entry]
    profiles = [(actor, dict(actor.room_zclips)[room_name]) for actor in actors
                if actor.restore_profile_on_entry and room_name in dict(actor.room_zclips)]
    if not active and not profiles:
        return source
    marker = "    local script entry() {\n"
    if source.count(marker) != 1:
        raise ValueError(f"Unexpected entry script for Actor Z-clip room {room_name}")
    calls = "".join(
        f"        setCurrentActor({actor.id});\n"
        f"        setActorZClip({actor.initial_zclip});\n"
        for actor in active)
    calls += "".join(
        f"        if (getActorRoom({actor.id}) == VAR_ROOM) {{\n"
        f"            setCurrentActor({actor.id});\n"
        f"            setActorZClip({plane});\n"
        "        }\n" for actor, plane in profiles)
    return source.replace(marker, marker + calls + "        setCurrentActor(VAR_EGO);\n", 1)


def inject_actor_talk_bindings(source: str, room_name: str, actors, room_asset=None) -> str:
    """Use Road's native getActorAt/actorObject dispatch; suppress old object hitboxes."""
    bound = [actor for actor in actors if actor.talk_hotspot is not None]
    if not bound:
        return source
    marker = "    local script entry() {\n"
    if source.count(marker) != 1:
        raise ValueError(f"Unexpected entry script for Actor Talk room {room_name}")
    calls = []
    for actor in bound:
        target = actor.talk_hotspot if actor.room == room_name else "0"
        calls.append(f"        actorObject[{actor.id}] = {target};\n")
        if actor.room == room_name:
            # State zero suppresses rendering, class 32 suppresses getObjectAt.
            calls.extend((object_state_code(room_asset, target, 0, "        "),
                          f"        setObjectClass({target},[160]);\n"))
    return source.replace(marker, marker + "".join(calls), 1)


def inject_actor_room_animations(source: str, room_name: str, actors, costumes) -> str:
    """Start each authored initial animation only on its first room entry."""
    active = [(index, actor) for index, actor in enumerate(actors)
              if actor.room == room_name and actor.initial_animation is not None]
    if not active:
        return source
    marker = "        ResRoom::showCursor();\n"
    if source.count(marker) != 1:
        raise ValueError(f"Unexpected entry script for Actor animation room {room_name}")
    costumes_by_name = {costume.name: costume for costume in costumes}
    calls = []
    for index, actor in active:
        costume = costumes_by_name.get(actor.costume)
        if costume is None:
            raise ValueError(f"Unknown native Actor costume: {actor.costume}")
        animation = next((item for item in costume.animations
                          if item.name == actor.initial_animation), None)
        if animation is None or animation.index is None:
            raise ValueError(f"Actor {actor.id} requires an explicitly indexed native animation")
        flag = f"__studioActorInitial{index}"
        calls.append(
            f"        if(!{flag}) {{\n"
            f"            {flag} = 1;\n"
            f"        animateActor({actor.id},{animation.index});\n"
            "        }\n")
    return source.replace(marker, marker + "".join(calls), 1)


def inject_actor_initial_flags(header: str, actors) -> str:
    """Declare shared native persistent bits for first-entry Actor animations."""
    active = [index for index, actor in enumerate(actors) if actor.initial_animation is not None]
    if not active:
        return header
    marker = "actor hero;\n"
    if header.count(marker) != 1:
        raise ValueError("Unexpected upstream shared Actor declaration for initial animations")
    declaration = "".join(f"bit __studioActorInitial{index};\n" for index in active)
    return header.replace(marker, marker + declaration, 1)


def inject_actor_count_rules(source: str, room_name: str, rules, actors, costumes, room_asset=None) -> str:
    """Compile typed COUNT conditions and object-state effects as native local scripts."""
    active = [rule for rule in rules if rule.effect.room == room_name]
    if not active:
        return source
    entry_marker = "    local script entry() {\n"
    if source.count(entry_marker) != 1:
        raise ValueError(f"Missing native room entry for COUNT rules: {room_name}")
    actors_by_id = {actor.id: actor for actor in actors}
    costumes_by_name = {costume.name: costume for costume in costumes}
    scripts = []
    calls_by_actor = {}
    for index, rule in enumerate(active):
        actor = actors_by_id[rule.condition.actor_id]
        costume = costumes_by_name[actor.costume]
        animation = next(animation for animation in costume.animations
                         if animation.name == actor.initial_animation)
        marker = f"        animateActor({actor.id},{animation.index});\n"
        if source.count(marker) != 1:
            raise ValueError(f"Missing native animation trigger for COUNT Actor: {actor.id}")
        name = f"watchActorCount{index}"
        scripts.append(
            f"    local script {name}() {{\n"
            f"        while(getActorAnimCounter1({actor.id}) < {rule.condition.minimum_count}) {{\n"
            "            breakScript();\n"
            "        }\n"
            + object_state_code(room_asset, rule.effect.hotspot_id, rule.effect.state, "        ")
            + "    }\n")
        calls_by_actor.setdefault(marker, []).append(f"        {name}();\n")
    source = source.replace(entry_marker, "".join(scripts) + entry_marker, 1)
    for marker, calls in calls_by_actor.items():
        source = source.replace(marker, marker + "".join(calls), 1)
    return source


def inject_actor_input_rules(source: str, room_name: str, rules, room_asset=None) -> str:
    """Add native verb branches for a bounded Actor COUNT input window."""
    active = [rule for rule in rules if rule.room == room_name]
    if not active:
        return source
    room_marker = f"room {room_name} {{\n"
    if source.count(room_marker) != 1:
        raise ValueError(f"Missing native room for input rules: {room_name}")
    # ScummC resolves object symbols while parsing each verb handler, so
    # references to objects defined later need explicit forward declarations.
    declarations = []
    for hotspot_id in sorted({effect.hotspot_id for rule in active
                              for effect in (rule.on_time, rule.too_late)}):
        marker = f"    object {hotspot_id};\n"
        if marker not in source:
            declarations.append(marker)
    first_definition = min((source.find(f"    object {rule.hotspot_id} {{\n")
                            for rule in active), default=-1)
    if first_definition < 0 or any(source.find(f"    object {rule.hotspot_id} {{\n") < 0
                                   for rule in active):
        raise ValueError(f"Missing native input hotspot definition in {room_name}")
    source = source[:first_definition] + "".join(declarations) + source[first_definition:]
    for rule in active:
        object_marker = f"    object {rule.hotspot_id} {{\n"
        if source.count(object_marker) != 1:
            raise ValueError(f"Missing native input hotspot: {rule.hotspot_id}")
        start = source.index(object_marker) + len(object_marker)
        end = source.find("    object ", start)
        if end == -1:
            end = source.find("    local script entry()", start)
        if end == -1:
            raise ValueError(f"Cannot isolate native hotspot: {rule.hotspot_id}")
        segment = source[start:end]
        marker = "        verb(int vrb, int objA, int objB) {\n"
        if segment.count(marker) != 1 or f"        case {rule.verb}:\n" in segment:
            raise ValueError(f"Conflicting native input verb on {rule.hotspot_id}")
        native = (
            f"        case {rule.verb}:\n"
            f"            if(getActorAnimCounter1({rule.actor_id}) < {rule.before_count}) {{\n"
            + object_state_code(room_asset, rule.on_time.hotspot_id, rule.on_time.state, "                ")
            + "            } else {\n"
            + object_state_code(room_asset, rule.too_late.hotspot_id, rule.too_late.state, "                ")
            + "            }\n"
            "            return;\n")
        source = source[:start] + segment.replace(marker, marker + native, 1) + source[end:]
    return source


def inject_actor_animation_triggers(source: str, room_name: str, triggers, actors, costumes) -> str:
    """Compile authored object-verb actions that restart native Actor animations."""
    active = [trigger for trigger in triggers if trigger.room == room_name]
    if not active:
        return source
    actors_by_id = {actor.id: actor for actor in actors}
    costumes_by_name = {costume.name: costume for costume in costumes}
    for trigger in active:
        actor = actors_by_id[trigger.actor_id]
        animation = next(item for item in costumes_by_name[actor.costume].animations
                         if item.name == trigger.animation)
        if animation.index is None:
            raise ValueError(f"Animation trigger {trigger.animation} lacks native index")
        object_marker = f"    object {trigger.hotspot_id} {{\n"
        if source.count(object_marker) != 1:
            raise ValueError(f"Missing native animation trigger hotspot: {trigger.hotspot_id}")
        start = source.index(object_marker) + len(object_marker)
        end = source.find("    object ", start)
        if end == -1:
            end = source.find("    local script entry()", start)
        if end == -1:
            raise ValueError(f"Cannot isolate native trigger hotspot: {trigger.hotspot_id}")
        segment = source[start:end]
        marker = "        verb(int vrb, int objA, int objB) {\n"
        if segment.count(marker) != 1 or f"        case {trigger.verb}:\n" in segment:
            raise ValueError(f"Conflicting native animation verb on {trigger.hotspot_id}")
        native = (f"        case {trigger.verb}:\n"
                  f"            animateActor({actor.id},{animation.index});\n"
                  "            return;\n")
        source = source[:start] + segment.replace(marker, marker + native, 1) + source[end:]
    return source


def named_music_reference(music_id, rooms):
    """Reuse the original ambient slot or bind a separately imported track once."""
    room = next((item.name for item in rooms if item.music_id == music_id), None)
    if room is not None:
        return room, music_id
    return "ResRoom", f"ASMusic_{music_id}"


def _music_targets(step):
    from .scumm_music_loop import MusicPositionStep
    from .scumm_music_queue import QueueMusicStartStep
    from .scumm_project import MusicCueStep, MusicLevelStep, SampleMusicStatusStep
    from .scumm_music_parts import MusicPartStep
    from .scumm_music_playback import MusicPlaybackStep
    from .scumm_music_groups import AssignMusicGroupStep

    if isinstance(step, QueueMusicStartStep):
        return (step.source, step.music_id)
    if isinstance(step, (MusicCueStep, MusicLevelStep, MusicPositionStep, SampleMusicStatusStep, AssignMusicGroupStep, MusicPartStep, MusicPlaybackStep)) and step.music_id is not None:
        return (step.music_id,)
    return ()


def named_music_bootstrap_assets(sequences, rooms):
    ids = {name for seq in sequences for step in seq.steps for name in _music_targets(step)}
    return {symbol: music_id for music_id in sorted(ids)
            for owner, symbol in (named_music_reference(music_id, rooms),) if owner == "ResRoom"}


def install_named_music_resources(source: str, assets):
    definitions = "".join(f'    sound {symbol} = "{symbol}.soun";\n' for symbol in assets)
    if not definitions:
        return source
    # ResRoom's native image and other parameters must precede resources.
    first_costume = "    cost egoCost"
    if source.count(first_costume) != 1:
        raise ValueError("Missing native ResRoom resource declarations")
    return source.replace(first_costume, definitions + first_costume, 1)


def _native_delay_source(seconds: int) -> str:
    minutes, remainder = divmod(seconds, 60)
    if remainder == 0 and minutes <= 65535:
        return f"delayMinutes({minutes});"
    if seconds <= 32767:
        return f"delaySeconds({seconds});"

    # Pinned ScummC folds purely literal arithmetic at signed 16-bit width.
    # Two consecutive reads of the room variable keep the zero runtime-only.
    # Build the value on the 32-bit VM stack without extra locals or yields.
    high, low = divmod(seconds, 1000)
    top, middle = divmod(high, 1000)
    expression = f"(VAR_ROOM - VAR_ROOM + {top}) * 1000 + {middle}"
    return f"delaySeconds(({expression}) * 1000 + {low});"


def inject_interaction_sequences(source: str, room_name: str, sequences, actors, costumes,
                                 room_asset=None, sound_assets=(), voice_charset=None,
                                 default_voice_language="en", classic_voices=(), *, inventory_rooms=(), music_assets=(),
                                 runtime_object_names=None, room_cues=(), state_lists=(), graphic_verbs=(),
                                 music_markers=None, shared_route_aliases=None,
                                 project_verbs=(), action_bar_verbs=(), native_inspection=None, state_grids=(), absolute_controls=False,
                                 text_slots=None, action_labels=None, notice_names=None, checkpoint_music_modes=(),
                                 music_groups=()) -> str:
    """Compile ordered, authored object-verb actions into native ScummC."""
    checkpoint_music_by_slot = dict(checkpoint_music_modes)
    from .scumm_music_loop import (ClearMusicLoopStep, MusicLoopStep, MusicPositionStep,
                                   music_beat_coordinates, music_loop_arguments)
    from .scumm_project import (AnimateActorStep, ObjectStateStep, SetGameVariableStep, SelectGameValueStep, MeasureGameValueGapStep, SampleRoomPositionStep, SampleMusicStatusStep, SampleCalendarValueStep, SampleScreenActionStep, CALENDAR_PARTS, game_value_expression, game_value_snapshot, ObjectClassStep, MoveObjectStep, RemovePlacedPropStep, RenameObjectStep, RenameActorStep, DelayStep, TimedObjectStateStep,
                                MoveActorStep, SavedActorPositionStep, TransferActorZClipStep, WalkActorStep, StopActorStep, WaitActorStep, WaitActorDrawIdleStep, WaitAnimationMarkerStep, WaitRoomObjectStep, FaceActorStep, ActorDrawLayerStep, ActorElevationStep, ActorTalkColorStep, ActorTalkPositionStep, ActorZClipStep,
                                FollowActorCameraStep, PanCameraStep, SetCameraStep, CameraScrollRangeStep, WaitCameraStep,
                                PickupObjectStep, InventoryHandoffStep, ActorCostumeStep, CostumePreloadStep, CostumeProtectionStep, CostumeEvictionHintStep, CombineInventoryStep, ChangeRoomStep, RemapSharedRoomRouteStep, RoomPreloadStep, RoomProtectionStep, RoomEvictionHintStep, EndGameStep, PauseGameStep, RestartGameStep, StopOtherScriptsStep, GameplayControlStep, ScriptedCheckpointStep, DrawScreenRectangleStep, MusicCueStep, MusicLevelStep, ScreenFadeStep, ScreenTransitionStep, ScreenShakeStep,
                                SoundEffectStep, VoiceLineStep, RoomCueStep, SCRIPT_CACHE_OPCODES, resolve_sequence_use_rule,
                                available_room_cues, game_variable_symbol, global_cue_symbol, room_cue_inputs, room_cue_layout,
                                relative_value_snapshot_names, requires_ordered_value_commit)
    from .scumm_music_queue import MUSIC_QUEUE_QUERIES, ClearMusicQueueStep, QueueMusicStartStep, SampleMusicQueueStep, plan_queued_music
    from .scumm_music_parts import MusicPartStep, music_part_command
    from .scumm_music_playback import MusicPlaybackStep, music_playback_command
    from .scumm_music_groups import MUSIC_GROUP_STEP_TYPES, music_group_command
    from .scumm_actor_movement_animation import (ActorMovementAnimationStep, movement_animation_command)
    from .scumm_actor_cadence import ActorAnimationCadenceStep, ActorWalkPaceStep
    from .scumm_room_notice import RoomNoticeStep, emit_room_notice, room_notice_literal

    live_name = None if notice_names is None else lambda part: notice_names.resolve(room_name, part)
    from .scumm_screen_overlay import overlay_room_source, show_screen_overlay
    from .studio_screen_overlay import ScreenOverlayStep
    from .scumm_room_object_start import (StartRoomObjectStep, StopRoomObjectStep,
                                        room_object_start_source, room_object_stop_source)
    from .scumm_custom_verbs import ActionBarPositionStep, ActionBarSlotStep
    from .scumm_action_position import SampleActionPositionStep
    from .scumm_action_room_image import RoomActionImageStep
    from .scumm_verb_presentation import VerbPresentationStep, VerbSnapshotStep, emit_verb_presentation, verb_visibility_commands
    from .scumm_verb_text_layout import TextLayoutSlots
    if text_slots is None:
        text_slots = TextLayoutSlots.for_project(project_verbs, sequences)
    from .scumm_room_membership import ROOM_OBJECT_MEMBERSHIP_KIND, room_object_membership_expression
    from .scumm_native_predicates import (ROOM_OBJECT_SCRIPT_RUNNING, ActorAnimationCountPredicate,
                                          INVENTORY_POSSESSED, EMPTY_INVENTORY_POSITION, InventoryPositionPredicate, inventory_condition_item,
                                          NativePredicate, native_predicate_source)
    from .scumm_proximity import DistancePredicate
    from .scumm_actor_reset import ActorResetStep
    from .scumm_queued_actor_turn import ActorTurnPolicyStep, QueuedActorTurnStep
    from .scumm_actor_scale import ActorScaleStep, actor_scale_operations
    from .scumm_actor_paths import ActorPathPolicyStep
    from .scumm_actor_palette_mapping import ActorPaletteStep
    from .scumm_palette_transition import RoomPaletteTransition
    from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer, palette_action_scummc
    from .scumm_room_cycle_speed import RoomCycleSpeed, cycle_speed_scummc
    from .scumm_room_palette_sets import RoomPaletteSwitch, room_palette_set_index

    def music_reference(music_id):
        if room_asset.music_id == music_id:
            return room_name, music_id
        return named_music_reference(music_id, inventory_rooms)

    def music_symbol(music_id):
        owner, symbol = music_reference(music_id)
        return symbol if owner == room_name else f"{owner}::{symbol}"

    def start_named_track(target):
        # Direct iMUSE references loaded sound memory; unlike startMusic it
        # does not load the resource on first use in the current room.
        return f"loadSound({target}); imStartSound({target});"

    def named_level(step, *, instant=False):
        target = music_symbol(step.music_id)
        if instant or step.centiseconds == 0:
            return f"imPlayerSetVolume({target}, {step.native_volume});"
        return f"imPlayerFade({target}, {step.native_volume}, {step.centiseconds});"

    definitions = {cue.id: cue for cue in room_cues if cue.room == room_name}
    cues = {cue.id: cue for cue in available_room_cues(room_cues, room_name)}
    # Native symbols are an export detail, independent of user labels and IDs.
    taken = set(re.findall(r"\bASRoomCue[0-9]+\b", source))
    cue_symbols = {}
    number = 0
    for cue_id, cue in cues.items():
        if cue.scope == "game":
            cue_symbols[cue_id] = global_cue_symbol(cue)
            continue
        while f"ASRoomCue{number}" in taken:
            number += 1
        cue_symbols[cue_id] = f"ASRoomCue{number}"
        number += 1

    from .scumm_state_lists import ShuffleStateListStep, dynamic_state_list_cell
    from .scumm_state_grid import dynamic_grid_cell

    list_lengths = {entry.id: len(entry.values) for entry in state_lists}
    grid_sizes = {entry.id: (len(entry.values), len(entry.values[0])) for entry in state_grids}

    from .scumm_charset_switch import TextCharsetColorsStep, TextCharsetStep

    control_cues = {cue.id for cue in cues.values() if cue.controls_gameplay}

    def ordered_control_cue(step):
        # Skipping a scene must not skip the routine that releases its input hold.
        return (isinstance(step, RoomCueStep) and step.cue_id in control_cues
                and step.operation in ("start", "stop"))

    def tracks_verb_snapshots(sequence):
        return sequence.skippable and any(isinstance(step, (VerbSnapshotStep, RoomActionImageStep))
                                          for step in sequence.steps)

    def tracks_awaited_results(sequence):
        return sequence.skippable and any(isinstance(step, RoomCueStep) and step.await_result
                                          for step in sequence.steps)

    def ordered_value_steps(sequence):
        return tracks_verb_snapshots(sequence) or tracks_awaited_results(sequence) or any(
            isinstance(step, (TextCharsetStep, TextCharsetColorsStep)) or requires_ordered_value_commit(step) or ordered_control_cue(step)
            for step in sequence.steps)

    def valid_list_index(name):
        if grid := dynamic_grid_cell(name):
            key, *axes = grid
            terms = []
            for axis, length in zip(axes, grid_sizes[key], strict=True):
                if isinstance(axis, str):
                    symbol = game_variable_symbol(axis)
                    upper = f"({symbol} - 1) <= 32767" if length == 32768 else f"{symbol} <= {length}"
                    terms.extend((f"{symbol} >= 1", upper))
            return " && ".join(dict.fromkeys(terms))
        dynamic = dynamic_state_list_cell(name)
        if dynamic is None:
            return None
        key, variable = dynamic
        index = game_variable_symbol(variable)
        length = list_lengths[key]
        # The largest list's upper bound cannot be encoded as a signed literal.
        upper = "(32767 + 1)" if length == 32768 else str(length)
        return f"{index} >= 1 && {index} <= {upper}"

    def choice_expression(value):
        if native := game_state_expression(value):
            return native
        return game_value_expression(value[4:]) if isinstance(value, str) else str(value)

    def choice_bounds(value):
        return valid_list_index(value[4:]) if isinstance(value, str) and value.startswith("var:") else None

    def guarded_expression(bounds, expression):
        # ScummC evaluates both sides of &&. Only the valid ternary arm reads arrays.
        return f"(({bounds}) ? ({expression}) : 0)" if bounds else expression

    def compare_game_value(name, operator, value):
        left = game_state_expression(name) or game_value_expression(name)
        if operator == "one_of":
            direct = []
            lazy = []
            for entry in value:
                expression = choice_expression(entry)
                if bounds := choice_bounds(entry):
                    lazy.append(guarded_expression(bounds, f"isAnyOf({left}, [{expression}])"))
                else:
                    direct.append(expression)
            if direct or not lazy:
                lazy.insert(0, f"isAnyOf({left}, [{','.join(direct)}])")
            comparison = " || ".join(lazy)
            bounds = valid_list_index(name)
        else:
            comparison = f"{left} {operator} {choice_expression(value)}"
            bounds = " && ".join(dict.fromkeys(b for b in (valid_list_index(name), choice_bounds(value)) if b))
        return guarded_expression(bounds, comparison)

    def variable_assignment(step, captured=None):
        symbol = game_value_expression(step.name)
        from_value = isinstance(step.value, str) and captured is None
        if captured is not None:
            expression = captured
        elif from_value:
            expression = game_value_expression(step.value)
        elif step.random_upper is None:
            expression = f"{symbol} + ({step.value})" if step.relative else str(step.value)
        elif step.value == 0:
            expression = f"getRandomNumber({step.random_upper})"
        else:
            expression = f"getRandomNumberRange({step.value},{step.random_upper})"
        assignment = f"{symbol} = {expression};"
        bounds = valid_list_index(step.name)
        if from_value:
            source_bounds = valid_list_index(step.value)
            bounds = " && ".join(dict.fromkeys(b for b in (bounds, source_bounds) if b))
        return f"if ({bounds}) {{ {assignment} }}" if bounds else assignment

    def sample_calendar_value(step):
        # The zero-operand v6 command updates the reserved time globals.
        _, expression = CALENDAR_PARTS[step.part]
        assignment = f"{game_value_expression(step.name)} = {expression};"
        bounds = valid_list_index(step.name)
        return ("getDateTime(); " + assignment if not bounds
                else f"if ({bounds}) {{ getDateTime(); {assignment} }}")

    def sample_room_position(step):
        subject = step.subject
        if step.axis == "direction":
            target = game_value_expression(step.name)
            # Direction 0 means west, not missing. Never call the native
            # direction reader for an unloaded or inventory object.
            assignment = (f"if (getObjectOwner({subject}) == 15 && getObjectX({subject}) >= 0) "
                          f"{{ {target} = getObjectDir({subject}); }} else {{ {target} = -1; }}")
            bounds = valid_list_index(step.name)
            return f"if ({bounds}) {{ {assignment} }}" if bounds else assignment
        query = (f"getRoomObject{step.axis.title()}({subject})" if step.subject_kind == "object-image"
                 else f"getObject{step.axis.upper()}({subject})")
        guards = ([f"getActorRoom({subject}) == VAR_ROOM"] if step.subject_kind == "actor"
                  else [f"getObjectOwner({subject}) == 15"])
        if bounds := valid_list_index(step.name):
            guards.append(bounds)
        assignment = f"{game_value_expression(step.name)} = {query};"
        if step.subject_kind != "actor":
            # The image queries require a loaded local object slot. The
            # ordinary position lookup safely returns -1 when one is absent.
            presence = f"getObjectX({subject})" if step.subject_kind == "object-image" else query
            assignment = f"if ({presence} >= 0) {{ {assignment} }}"
        return f"if ({' && '.join(guards)}) {{ {assignment} }}"

    def actor_saved_position_code(step):
        actor = step.actor_id
        x, y = map(game_value_expression, (step.x_value, step.y_value))
        bounds = [f"getActorRoom({actor}) == VAR_ROOM"]
        bounds.extend(dict.fromkeys(b for ref in (step.x_value, step.y_value) if (b := valid_list_index(ref))))
        # ScummC evaluates both sides of &&. Check list indices in an outer
        # branch before evaluating any dynamic cell, not merely in a conjunct.
        extent = f"{x} >= 0 && {x} < {room_asset.geometry.room_width} && {y} >= 0 && {y} < {room_asset.geometry.room_height}"
        motion = f"walkActorTo({actor}, {x}, {y})" if step.walk else f"putActorAt({actor}, {x}, {y}, VAR_ROOM)"
        return (f"            if ({' && '.join(bounds)}) {{\n"
                f"                if ({extent}) {motion};\n"
                "            }\n")

    def measure_gap_assignment(step):
        target, left, right = map(game_value_expression, (step.name, step.left, step.right))
        bounds = " && ".join(dict.fromkeys(
            b for name in (step.name, step.left, step.right) if (b := valid_list_index(name))
        ))
        if step.point is None:
            assignment = f"{target} = abs({left} - {right});"
        else:
            x, y = step.point
            g = room_asset.geometry
            assignment = (f"if ({left} >= 0 && {left} < {g.room_width} && "
                          f"{right} >= 0 && {right} < {g.room_height}) "
                          f"{{ {target} = getDistPtPt({left},{right},{x},{y}); }}")
        return f"if ({bounds}) {{ {assignment} }}" if bounds else assignment

    def select_value_assignment(step):
        index = game_value_expression(step.index)
        target = game_value_expression(step.name)
        fallback_value = step.fallback
        if fallback_value is None and not step.values:
            return ""
        member_bounds = [choice_bounds(value) for value in step.values]
        fallback_bounds = choice_bounds(fallback_value)
        needs_split = fallback_bounds or any(member_bounds)
        in_range = f"{index} >= 1 && {index} <= {len(step.values)}"
        if not needs_split:
            values = ",".join(map(choice_expression, step.values))
            args = f"{index} - 1, [{values}]"
            if fallback_value is None:
                code = f"if ({in_range}) {{ {target} = pickOneOf({args}); }}"
            else:
                code = f"{target} = pickOneOfDefault({args}, {choice_expression(fallback_value)});"
        else:
            invalid = [f"!({in_range})"]
            values = []
            for i, (value, member_guard) in enumerate(zip(step.values, member_bounds, strict=True), 1):
                expression = choice_expression(value)
                if member_guard:
                    invalid.append(f"({index} == {i} && !({member_guard}))")
                values.append(guarded_expression(member_guard, expression))
            invalid = " || ".join(invalid)
            # Guard the selected member before using pickOneOf. Other dynamic
            # arguments are eager, but their guarded results are not selected.
            choose = (f"{target} = pickOneOf({index} - 1, [{','.join(values)}]);"
                      if values else "")
            if fallback_value is None:
                code = f"if (!({invalid})) {{ {choose} }}"
            else:
                fallback = f"{target} = {choice_expression(fallback_value)};"
                if fallback_bounds:
                    fallback = f"if ({fallback_bounds}) {{ {fallback} }}"
                code = f"if ({invalid}) {{ {fallback} }}"
                if choose:
                    code += f" else {{ {choose} }}"
        bounds = " && ".join(dict.fromkeys(b for b in (valid_list_index(step.index), valid_list_index(step.name)) if b))
        return f"if ({bounds}) {{ {code} }}" if bounds else code

    from .scumm_queued_game_actions import AuthoredPlayerCommand, QueuedGameActionStep

    from .scumm_cue_cases import CueCases
    from .scumm_cue_condition import BranchCue, ContinueCueIf, CueComparison, cue_call_values, local_cue_value, walk_cue_actions
    from .scumm_cue_repeat import CueRepeatAction, emit_cue_repeat

    from .scumm_cue_local_layout import CueTemporaryValue
    from .scumm_named_calculation import CalculateWithNamedFormula
    from .scumm_value_calculation import CalculateGameValueStep

    def actor_move_action(step, indent):
        actor = step.actor_id
        ready = f"getActorRoom({actor}) == VAR_ROOM"
        if isinstance(step, WalkActorStep):
            commands = (f"walkActorTo({actor}, {step.x}, {step.y});",)
        elif isinstance(step, WaitActorStep):
            if step.event == "redraw":
                # A classic v6 update paints the room between script passes.
                # waitForAnimation polls for a *clear* redraw flag, which a
                # costume changing every update can reassert indefinitely.
                ready += f" && getActorCostume({actor}) != 0"
                commands = ("breakScript();",)
            else:
                commands = (f"waitForActor({actor});",)
        else:
            commands = (f"setCurrentActor({actor});", "setActorStanding();", "setCurrentActor(VAR_EGO);")
        return (f"{indent}if ({ready}) {{\n"
                + "".join(f"{indent}    {command}\n" for command in commands)
                + f"{indent}}}\n")

    def branch_source(step, indent, test, render):
        inner = indent + "    "
        yes = "".join(render(child, inner) for child in step.when_true)
        no = "".join(render(child, inner) for child in step.when_false)
        if not yes:
            return f"{indent}unless ({test}) {{\n{no}{indent}}}\n" if no else ""
        code = f"{indent}if ({test}) {{\n{yes}{indent}}}"
        if no:
            code += f" else {{\n{no}{indent}}}"
        return code + "\n"

    from .scumm_timed_interaction_branch import BRANCH_PROGRESS, timed_branch_source

    def interaction_branch_condition(step):
        value = (f"var:{step.value}" if isinstance(step.value, str)
                 and game_state_expression(step.value) is None else step.value)
        return compare_game_value(step.name, step.operator, value)

    def interaction_branch_wait(step):
        if isinstance(step, DelayStep):
            return _native_delay_source(step.seconds)
        if isinstance(step, WaitScriptUpdates):
            return step.scummc()
        return None

    def interaction_case_symbol(name):
        return game_state_expression(name) or game_value_expression(name)

    def timed_interaction_branch(step):
        return isinstance(step, (BranchCue, CueCases)) and any(
            isinstance(child, (DelayStep, WaitScriptUpdates)) for child in walk_cue_actions((step,)))

    def tracks_timed_branches(sequence):
        return sequence.skippable and any(map(timed_interaction_branch, sequence.steps))

    def interaction_value_branch(step, indent):
        if isinstance(step, BranchCue):
            return branch_source(step, indent, interaction_branch_condition(step), interaction_value_branch)
        if isinstance(step, CueCases):
            def emit(children, pad):
                return "".join(interaction_value_branch(child, pad) for child in children)
            return step.scummc(interaction_case_symbol, emit, indent)
        if isinstance(step, ObjectStateStep):
            return object_state_code(room_asset, step.hotspot_id, step.state, indent)
        if isinstance(step, SetGameVariableStep):
            code = variable_assignment(step)
        elif isinstance(step, (CalculateGameValueStep, CalculateWithNamedFormula)):
            code = step.scummc(game_value_expression, valid_list_index)
        else:
            raise ValueError("Unsupported interaction value-branch step")
        return f"{indent}{code}\n"

    def cue_action(step, indent, captured=None, temporaries=None, repetitions=1, until_stopped=False):
        def operand_symbol(operand):
            if native := game_state_expression(operand):
                return native
            name = local_cue_value(operand)
            return game_value_expression(operand) if name is None else temporaries[name]

        if isinstance(step, RoomCueStep):
            if step.await_result:
                return await_cue_result(step, indent, temporaries)
            if step.operation == "start":
                return start_cue(step.cue_id, indent, step.argument_bindings,
                                 temporaries=temporaries, result_target=step.result_target)
            if step.operation == "stop":
                return cancel_cue(step.cue_id, indent)
            target = cue_symbols[step.cue_id]
            return cue_bounded_wait(step.timeout_seconds, target, indent)
        if isinstance(step, CueTemporaryValue):
            return f"{indent}{step.scummc(temporaries[step.name], captured, game_variable_symbol)}\n"
        if isinstance(step, BranchCue):
            return branch_source(step, indent, step.expression(operand_symbol),
                                 lambda child, level: cue_action(child, level, captured, temporaries, repetitions, until_stopped))
        if isinstance(step, CueCases):
            def render_actions(steps, level):
                return "".join(cue_action(child, level, captured, temporaries, repetitions, until_stopped) for child in steps)
            return step.scummc(operand_symbol, render_actions, indent)
        if isinstance(step, CueRepeatAction):
            return step.scummc(repetitions, indent, until_stopped=until_stopped)
        if isinstance(step, ContinueCueIf):
            return f"{indent}{step.scummc(operand_symbol)}\n"
        if isinstance(step, AuthoredPlayerCommand):
            return step.scummc(room_name, indent, resource_room=bool(shared_route_aliases))
        if isinstance(step, (WaitForActiveMessage, StopActiveMessage)):
            return f"{indent}{step.scummc()}\n"
        if isinstance(step, QueuedGameActionStep):
            return step.scummc(indent)
        if isinstance(step, GameplayControlStep):
            return f"{indent}{gameplay_control_action(step)}\n"
        if isinstance(step, RemapSharedRoomRouteStep):
            return f"{indent}{remap_room_route(step.route_id, step.room, shared_route_aliases)}\n"
        if isinstance(step, SoundEffectStep):
            return f"{indent}{step.operation}Sound({step.sound_id});\n"
        if isinstance(step, (WalkActorStep, WaitActorStep, StopActorStep)):
            return actor_move_action(step, indent)
        if isinstance(step, RoomNoticeStep):
            return emit_room_notice(step, indent, voice_charset.byte_for if voice_charset else None,
                                    live_name=live_name,
                                    value_symbol=(game_variable_symbol(step.value_name)
                                                  if step.value_name is not None else None))
        if isinstance(step, ObjectStateStep):
            return object_state_code(room_asset, step.hotspot_id, step.state, indent)
        if isinstance(step, DelayStep):
            return f"{indent}{_native_delay_source(step.seconds)}\n"
        if isinstance(step, WaitScriptUpdates):
            return f"{indent}{step.scummc()}\n"
        if isinstance(step, CalculateGameValueStep):
            def expression(ref):
                name = local_cue_value(ref)
                return game_value_expression(ref) if name is None else temporaries[name]

            return f"{indent}{step.scummc(expression, valid_list_index)}\n"
        if isinstance(step, SetGameVariableStep):
            local = captured[step.value] if captured is not None and step.capture_at_cue_start else None
            return f"{indent}{variable_assignment(step, local)}\n"
        return f"{indent}{palette_action_scummc(step)}\n"

    def cue_bounded_wait(seconds, target, indent):
        return (f"{indent}ASCueWaitLeft = {seconds} * 60;\n"
                f"{indent}while (ASCueWaitLeft > 0 && isScriptRunning({target})) {{\n"
                f"{indent}    breakScript();\n"
                f"{indent}    ASCueWaitLeft -= VAR_TIMER;\n{indent}}}\n")

    def cue_arguments(cue, bindings, temporaries):
        values = cue_call_values(room_cue_inputs(cue), bindings, locals=temporaries)
        return tuple(str(value) if type(value) is int else
                     temporaries[local_cue_value(value)] if local_cue_value(value) is not None
                     else game_variable_symbol(value[4:]) for value in values)

    def await_cue_result(step, indent, temporaries=None, *, skippable=False):
        from .scumm_cue_local_layout import awaited_symbol
        from .scumm_project import room_cue_temporaries

        temporaries = temporaries or {}
        cue = cues[step.cue_id]
        inputs = room_cue_inputs(cue)
        captured = {name: awaited_symbol(index) for index, name in enumerate(inputs)}
        scratch = {name: awaited_symbol(index) for index, name in enumerate(room_cue_temporaries(cue), len(inputs))}
        local = local_cue_value(step.result_target)
        destination = temporaries[local] if local is not None else game_variable_symbol(step.result_target)
        # Match new native script semantics on every invocation, even after
        # a prior call used the same compiler slots.
        prelude = [f"{indent}{slot} = {value};\n" for slot, value in
                   zip(captured.values(), cue_arguments(cue, step.argument_bindings, temporaries))]
        prelude.extend(f"{indent}{slot} = 0;\n" for slot in scratch.values())
        publish = f"{indent}{destination} = {cue_result(cue, scratch)};\n"
        if not skippable:
            body = "".join(cue_action(child, indent, captured, scratch) for child in cue.steps)
            return "".join(prelude) + body + publish

        def operand(value):
            if native := game_state_expression(value):
                return native
            name = local_cue_value(value)
            return game_value_expression(value) if name is None else scratch[name]

        regular, pending = timed_branch_source(
            cue.steps, indent, lambda child: child.expression(operand),
            lambda child, pad: cue_action(child, pad, captured, scratch), interaction_branch_wait,
            skippable=True, case_symbol=operand, progress="ASAwaitProgress")
        capture = "".join(prelude) + f"{indent}ASAwaitCaptured = 1;\n"
        # Escape may happen before this call, or while its own locals still
        # belong to a live invocation. In the latter case neither recapture
        # inputs nor repeat value operations already committed by its cursor.
        fallback = (f"{indent}if (ASAwaitCaptured == 0) {{\n"
                    + "".join("    " + line for line in capture.splitlines(keepends=True))
                    + f"{indent}}}\n")
        complete = publish + f"{indent}ASAwaitCaptured = 0;\n"
        return capture + regular + complete, fallback + pending + complete

    def cue_result(cue, temporaries):
        value = cue.result_value
        if isinstance(value, str):
            local = local_cue_value(value)
            return temporaries[local] if local is not None else game_variable_symbol(value)
        return value

    def start_cue(cue_id, indent, bindings=(), *, temporaries=None, result_target=None):
        name = cue_symbols[cue_id]
        cue = cues[cue_id]
        temporaries = temporaries or {}
        arguments = cue_arguments(cue, bindings, temporaries)
        source = indent + _cue_start(name, arguments, cue.native_start_flags) + "\n"
        if result_target is not None:
            local = local_cue_value(result_target)
            target = temporaries[local] if local is not None else game_variable_symbol(result_target)
            source += f"{indent}{target} = VAR_RETURN;\n"
        return source

    def cancel_cue(cue_id, indent):
        name = cue_symbols[cue_id]
        effects = (cue_action(action, indent + "    ") for action in cues[cue_id].on_cancel)
        return (f"{indent}if (isScriptRunning({name})) {{\n"
                f"{indent}    stopScript({name});\n"
                + "".join(effects)
                + f"{indent}}}\n")

    def actor_setting_code(step, indent, room="VAR_ROOM"):
        operations = actor_scale_operations(step) if isinstance(step, ActorScaleStep) else (step.operation(),)
        op = "".join(f"{indent}    {command}\n" for command in operations)
        return (f"{indent}if (getActorRoom({step.actor_id}) == {room}) {{\n"
                f"{indent}    setCurrentActor({step.actor_id});\n"
                f"{op}{indent}    setCurrentActor(VAR_EGO);\n{indent}}}\n")

    def movement_animation_code(step, indent, room="VAR_ROOM"):
        actor = actors_by_id[step.actor_id]
        costume = costumes_by_name[actor.costume]
        return (f"{indent}if (getActorRoom({actor.id}) == {room} && "
                f"getActorCostume({actor.id}) == ResRoom::{costume.name}Cost) {{\n"
                f"{indent}    setCurrentActor({actor.id});\n"
                f"{indent}    {movement_animation_command(step, costume)}\n"
                f"{indent}    setCurrentActor(VAR_EGO);\n{indent}}}\n")

    def costume_change(step, indent):
        frames = {row.name: row.index for row in costumes_by_name[step.costume].animations}
        roles = (("Init", frames.get("init", frames.get("stand", 1))),
                 ("Walk", frames.get("walk", 2)), ("Stand", frames.get("stand", 3)))
        return "".join(f"{indent}{line}\n" for line in (
            f"setCurrentActor({step.actor_id});",
            *(f"setActor{role}Frame({index});" for role, index in roles),
            f"setActorTalkFrame({frames.get('talk_start', 4)},{frames.get('talk_stop', 5)});",
            f"setActorCostume(ResRoom::{step.costume}Cost);",
            "setCurrentActor(VAR_EGO);",
        ))

    def palette_command(step):
        if isinstance(step, RoomShadowStep):
            return step.scummc()
        if isinstance(step, RoomPaletteTransition):
            if room_asset is None:
                raise ValueError("Palette transitions require the native room context.")
            return step.scummc(room_asset.palette_sets)
        if isinstance(step, RoomPaletteSwitch):
            if room_asset is None:
                raise ValueError("Palette switching requires the native room context.")
            return f"setRoomPalette({room_palette_set_index(step.name, room_asset.palette_sets)});"
        return palette_action_scummc(step)
    from .scumm_room_transitions import room_transition_argument

    passage_endings = tuple(item for item in sequences
                            if item.story_generated and item.verb == "WalkTo")
    if passage_endings:
        if room_asset is None or room_asset.name != room_name:
            raise ValueError("Story passage ending requires the native room context")
        from .scumm_assets import passage_symbol
        # The existing traversal flag is set only inside the successful
        # forward WalkTo branch immediately before startRoom. Check it in
        # the destination entry script; other entrances cannot end the game.
        returns = {hotspot.return_of for hotspot in room_asset.hotspots}
        refs = tuple(f"{item.room}::{item.hotspot_id}" for item in passage_endings)
        completion = "".join(f"        if({passage_symbol(ref)}) shutdown();\n"
                             for ref in refs if ref in returns)
        if completion:
            marker = "    local script entry() {\n"
            if source.count(marker) != 1:
                raise ValueError("Missing native entry for Story passage ending")
            end = source.index("\n    }\n", source.index(marker)) + 1
            source = source[:end] + completion + source[end:]
    active = [sequence for sequence in sequences
              if sequence.room == room_name and sequence not in passage_endings]
    if not active and not definitions:
        return source
    source = overlay_room_source(source, [step for sequence in active for step in sequence.steps
                                          if isinstance(step, ScreenOverlayStep)], room_name)
    action_icons = {step.object_id for sequence in active for step in sequence.steps
                    if isinstance(step, RoomActionImageStep) and step.object_id is not None}
    if action_icons:
        # The target can appear later than the interaction's own object.
        # ScummC resolves resource names while parsing that first verb body.
        declarations = "".join(f"    object {name};\n" for name in sorted(action_icons)
                               if f"    object {name};\n" not in source)
        if declarations:
            first_object = re.search(r"^    object [A-Za-z][A-Za-z0-9_]* \{\n", source, re.M)
            if first_object is None:
                raise ValueError(f"No native room object definitions in {room_name}")
            source = source[:first_object.start()] + declarations + source[first_object.start():]

    def transfer_plane(step):
        if step.plane != -1:
            return step.plane
        actor = next(a for a in actors if a.id == step.actor_id)
        return actor.initial_zclip if step.room == actor.room else dict(actor.room_zclips)[step.room]

    def interaction_plane(step):
        if step.plane != -1:
            return step.plane
        actor = next(a for a in actors if a.id == step.actor_id)
        return actor.initial_zclip if room_name == actor.room else dict(actor.room_zclips)[room_name]

    destinations = {step.room for sequence in active for step in sequence.steps
                    if isinstance(step, (TransferActorZClipStep, ChangeRoomStep, RemapSharedRoomRouteStep,
                                          RoomPreloadStep, RoomProtectionStep, RoomEvictionHintStep))}
    destinations.update(sequence.condition_native.target_room for sequence in active
                        if isinstance(sequence.condition_native, NativePredicate)
                        and sequence.condition_native.target_room is not None
                        and sequence.condition_native.target_room != room_name)
    destinations.update(step.room for cue in cues.values() for step in walk_cue_actions((*cue.steps, *cue.on_cancel))
                        if isinstance(step, RemapSharedRoomRouteStep))
    source = "".join(f"room {target};\n" for target in sorted(destinations)
                     if f"room {target};\n" not in source) + source
    room_sounds = tuple(asset for asset in sound_assets if asset.room == room_name)
    from .scumm_classic_voice_source import emit_classic_voice_line
    room_voices = {(entry.sound_id,entry.resource.marks):entry.resource
                   for entry in classic_voices if entry.room == room_name}
    actors_by_id = {actor.id: actor for actor in actors}
    costumes_by_name = {costume.name: costume for costume in costumes}
    recipes = {rule.result_id: rule for rule in room_asset.combine_rules} if room_asset else {}
    timers = {step.hotspot_id: (f"ASWindowTimer{index}", step)
              for index, step in enumerate(step for sequence in active for step in sequence.steps
                                           if isinstance(step, TimedObjectStateStep))}
    targets = {step.hotspot_id for sequence in active for step in sequence.steps
               if isinstance(step, (ObjectStateStep, ObjectClassStep, MoveObjectStep, RenameObjectStep,
                                    PickupObjectStep, InventoryHandoffStep, TimedObjectStateStep))}
    targets.update(step.object_id for sequence in active for step in sequence.steps
                   if isinstance(step, ObjectImageCursorStep))
    targets.update(child.hotspot_id for sequence in active for branch in sequence.steps
                   if isinstance(branch, (BranchCue, CueCases)) for child in walk_cue_actions((branch,))
                   if isinstance(child, ObjectStateStep))
    for step in (step for sequence in active for step in sequence.steps
                 if isinstance(step, CombineInventoryStep)):
        targets.add(step.result_id)
        recipe = recipes.get(step.result_id)
        if recipe is not None:
            targets.update((recipe.first_id, recipe.second_id))
    targets.update(step.target for sequence in active for step in sequence.steps if isinstance(step, RemovePlacedPropStep))
    targets.update(step.hotspot_id for cue in definitions.values() for step in walk_cue_actions((*cue.steps, *cue.on_cancel))
                   if isinstance(step, ObjectStateStep))
    targets.update(step.target for cue in definitions.values() for step in walk_cue_actions(cue.steps)
                   if isinstance(step, AuthoredPlayerCommand))
    targets.update(step.target_id for item in active for step in item.steps
                   if isinstance(step, PlaceActorAtObjectStep)
                   or (isinstance(step, (WalkActorTargetStep, FaceActorTargetStep)) and step.target_kind == "object"))
    def decision_sources(steps):
        for step in walk_cue_actions(steps):
            if isinstance(step, (CueComparison, CueCases)):
                yield step.name
                if isinstance(step, CueComparison):
                    yield step.value

    targets.update(subject for entry in (*definitions.values(), *active)
                   for operand in decision_sources(entry.steps)
                   if (subject := object_state_subject(operand)))
    # ScummC parses verb bodies in room-object definition order. Declare
    # later action targets without changing already resolvable room resources.
    for sequence in active:
        later_action_targets = {step.object_id for step in sequence.steps
                                if isinstance(step, (StartRoomObjectStep, StopRoomObjectStep, WaitRoomObjectStep))}
        predicate = sequence.condition_native
        later_action_targets.update(step.subject for step in sequence.steps
                                    if isinstance(step, SampleRoomPositionStep) and step.subject_kind != "actor")
        if ((isinstance(predicate, NativePredicate) and predicate.kind == INVENTORY_POSSESSED
                and predicate.owner is not None)
                or (isinstance(predicate, InventoryPositionPredicate) and predicate.subject != EMPTY_INVENTORY_POSITION)):
            target = inventory_condition_item(predicate.subject, inventory_rooms, room_name)
            if "::" in target:
                targets.add(target)
            else:
                later_action_targets.add(target)
        if isinstance(predicate, NativePredicate) and predicate.kind in (
                ROOM_OBJECT_SCRIPT_RUNNING, ROOM_OBJECT_MEMBERSHIP_KIND):
            if "::" in predicate.subject:
                targets.add(predicate.subject)
            else:
                later_action_targets.add(predicate.subject)
        state_sources = [step.source for step in sequence.steps if isinstance(step, SampleGameStateStep)]
        state_sources.extend(decision_sources(sequence.steps))
        if native_inspection is not None and sequence is native_inspection[0]:
            from .scumm_native_inspection import inspection_points
            state_sources.extend(point.variable for point in inspection_points(native_inspection[1]))
        for reference in state_sources:
            if subject := object_state_subject(reference):
                (targets if "::" in subject else later_action_targets).add(subject)
        owner = source.find(f"    object {sequence.hotspot_id} {{\n")
        targets.update(target for target in later_action_targets
                       if source.find(f"    object {target} {{\n") > owner)
    # A proximity target can be defined after the interaction that queries it.
    targets.update(endpoint.resource for item in active
                   if isinstance(item.condition_native, DistancePredicate)
                   for endpoint in (item.condition_native.left, item.condition_native.right)
                   if endpoint.kind == "object")
    targets.update(ref for item in active for ref in item.requires_inventory)
    targets.update(item.condition_hotspot_id for item in active if item.condition_hotspot_id is not None)
    targets.update(target for item in active for _, target, _, _ in item.condition_tail
                   if not target.startswith("var:"))
    # ScummC resolves qualified object resources at global scope. Declare
    # their owning rooms first; the state itself remains native and global.
    external = {target for target in targets if "::" in target}
    external_rooms = {target.split("::", 1)[0] for target in external}
    if external:
        marker = f"room {room_name} {{"
        if source.count(marker) != 1:
            raise ValueError(f"Missing native interaction room: {room_name}")
        global_declarations = "".join(f"room {name};\n" for name in sorted(external_rooms)
                                      if f"room {name};\n" not in source)
        global_declarations += "".join(f"object {target};\n" for target in sorted(external)
                                       if f"object {target};\n" not in source)
        source = source.replace(marker, global_declarations + marker, 1)
    declarations = [f"    object {target};\n" for target in sorted(targets - external)
                    if f"    object {target};\n" not in source]
    if definitions:
        # A cue can name any object in its room. Place its declaration
        # before verb bodies and after room resources, never above sounds.
        first_object = re.search(r"^    object \w+ \{\n", source, re.MULTILINE)
        first = first_object.start() if first_object else source.find("    local script entry()")
    else:
        first = min(source.find(f"    object {sequence.hotspot_id} {{\n") for sequence in active)
    if first < 0 or any(source.find(f"    object {sequence.hotspot_id} {{\n") < 0
                        for sequence in active):
        raise ValueError(f"Missing native interaction hotspot in {room_name}")
    declarations += [f"    {resource.declaration()}\n" for resource in room_voices.values()]
    if room_sounds:
        # ScummC parses room parameters (image/boxd/zplanes) before resource
        # declarations: sound resources therefore belong before the objects.
        declarations += [f'    sound {asset.id} = "{asset.id}.soun";\n'
                         for asset in sorted(room_sounds, key=lambda item: item.id)
                         if f'    sound {asset.id} = "{asset.id}.soun";\n' not in source]
    named_refs = {music_reference(name) for seq in active for step in seq.steps for name in _music_targets(step)}
    if music_markers is None:
        music_markers, _ = plan_queued_music(sequences, music_assets)
    external_music = sorted((owner, symbol) for owner, symbol in named_refs if owner != room_name)
    if external_music:
        marker = f"room {room_name} {{"
        header = "".join(f"room {owner};\n" for owner in sorted({owner for owner, _ in external_music})
                         if owner != "ResRoom" and f"room {owner};\n" not in source)
        header += "".join(f"sound {owner}::{symbol};\n" for owner, symbol in external_music)
        source = source.replace(marker, header + marker, 1)
        first += len(header)
    if timers:
        entry_marker = "    local script entry() {\n"
        if source.count(entry_marker) != 1:
            raise ValueError("Missing native entry for timed room state")
        # A local script is discarded when changing rooms. Expire an abandoned
        # active window at the next entry instead of leaving it permanently armed.
        def expire_window(target, step):
            return object_state_code(room_asset, target, step.expired_state, "        ",
                                     guard=f"getObjectState({target}) == {step.active_state}")

        recovery = "".join(expire_window(target, step) for target, (_, step) in timers.items())
        source = source.replace(entry_marker, entry_marker + recovery, 1)
        declarations += [
            f"    local script {name}() {{\n"
            f"        delaySeconds({step.seconds});\n"
            + expire_window(target, step)
            + "    }\n"
            for target, (name, step) in timers.items()]
    from .scumm_cue_handoff import emit_cue_handoff
    from .scumm_cue_result import awaited_slot_count

    def cue_signature(cue):
        name = cue_symbols[cue.id].rsplit("::", 1)[-1]
        local = "local " if cue.scope == "room" else ""
        captured = room_cue_layout(cue).argument_symbols()
        parameters = ",".join(f"int {name}" for name in captured.values())
        return f"    {local}script {name}({parameters})", captured

    local_handoff = any(cue.handoff_to is not None and cues[cue.handoff_to].scope == "room"
                        for cue in definitions.values())
    local_calls = any(isinstance(step, RoomCueStep) and cues[step.cue_id].scope == "room"
                      for cue in definitions.values() for step in walk_cue_actions(cue.steps))
    if local_handoff or local_calls:
        # Declare in the usual definition order so existing local addresses
        # are unchanged even if an earlier routine transfers to a later one.
        declarations.extend(cue_signature(cue)[0] + ";\n"
                            for cue in definitions.values() if cue.scope == "room")
    for cue in definitions.values():
        signature, captured = cue_signature(cue)
        layout = room_cue_layout(cue, awaited=awaited_slot_count(cue.steps, cues))
        temporaries = layout.temporary_symbols()
        actions = "".join(cue_action(step, "        ", captured, temporaries, cue.repetitions,
                                     cue.repeat_until_stopped) for step in cue.steps)
        body = layout.declarations("        ") + emit_cue_repeat(
            cue.repetitions, actions, "        ", until_stopped=cue.repeat_until_stopped,
            has_boundary_actions=any(isinstance(step, CueRepeatAction) for step in walk_cue_actions(cue.steps)))
        if cue.handoff_to is not None:
            target = cues[cue.handoff_to]
            arguments = tuple(game_variable_symbol(value) for value in room_cue_inputs(target))
            body += emit_cue_handoff(target, cue_symbols[target.id], arguments, "        ")
        if cue.result_value is not None:
            body += f"        return {cue_result(cue, temporaries)};\n"
        declarations.append(f"{signature} {{\n{body}    }}\n")
    from .scumm_zone_trigger import emit_zone_watcher
    zone_symbols = {}
    zone_taken = set(re.findall(r"\bASZoneWatch[0-9]+\b", source)) | {actor.id for actor in actors}
    number = 0
    for cue in definitions.values():
        if cue.zone_trigger is None or not cue.steps:
            continue
        while f"ASZoneWatch{number}" in zone_taken:
            number += 1
        zone_symbols[cue.id] = symbol = f"ASZoneWatch{number}"
        number += 1
        declarations.append(emit_zone_watcher(symbol, cue.zone_trigger, start_cue(cue.id, "                    ")))
    # Each authored wait owns two room-local slots. The supervisor owns the
    # deadline even if another interaction interrupts the caller.
    draw_waits = {}
    taken = set(re.findall(r"\bASDraw(?:Worker|Watch)[0-9]+\b", source)) | {actor.id for actor in actors}
    number = 0
    for sequence in active:
        for index, step in enumerate(sequence.steps):
            if not isinstance(step, WaitActorDrawIdleStep):
                continue
            while {f"ASDrawWorker{number}", f"ASDrawWatch{number}"} & taken:
                number += 1
            worker = f"ASDrawWorker{number}"
            watch = f"ASDrawWatch{number}"
            number += 1
            draw_waits[id(sequence), index] = watch
            actor = step.actor_id
            result = game_variable_symbol(step.name)
            drawable = f"getActorRoom({actor}) == VAR_ROOM && getActorCostume({actor}) != 0"
            declarations.append(
                f"    local script {worker}() {{\n"
                f"        waitForAnimation({actor});\n"
                "    }\n"
                f"    local script {watch}() {{\n"
                "        int ASDrawRemaining;\n"
                f"        {result} = 0;\n"
                f"        if ({drawable}) {{\n"
                f"            {worker}();\n"
                f"            ASDrawRemaining = {step.updates};\n"
                f"            while (ASDrawRemaining > 0 && isScriptRunning({worker}) && {drawable}) {{\n"
                "                ASDrawRemaining -= 1;\n"
                "                breakScript();\n"
                "            }\n"
                f"            if (isScriptRunning({worker})) stopScript({worker});\n"
                f"            else if ({drawable}) {result} = 1;\n"
                "        }\n"
                "    }\n"
            )
    source = source[:first] + "".join(declarations) + source[first:]
    grouped = {}
    for sequence in active:
        grouped.setdefault((sequence.hotspot_id, sequence.verb), []).append(sequence)

    asset_room = "VAR_ROOM_RESOURCE" if shared_route_aliases else "VAR_ROOM"

    def inventory_action(step, indent):
        if isinstance(step, PickupObjectStep):
            origin = step.hotspot_id.split("::", 1)[0] if "::" in step.hotspot_id else asset_room
            return (f"{indent}if(getObjectOwner({step.hotspot_id}) != VAR_EGO) "
                    f"pickupObject({step.hotspot_id},{origin});\n"
                    + object_state_code(room_asset, step.hotspot_id, 0, indent))
        if isinstance(step, InventoryHandoffStep):
            source, recipient = (("VAR_EGO", step.actor_id) if step.to_actor
                                 else (step.actor_id, "VAR_EGO"))
            return (f"{indent}if(getObjectOwner({step.hotspot_id}) == {source}) "
                    f"setObjectOwner({step.hotspot_id},{recipient});\n")
        recipe = recipes.get(step.result_id)
        if recipe is None:
            raise ValueError(f"Missing native combination recipe: {step.result_id}")
        return (f"{indent}if(getObjectOwner({recipe.first_id}) == VAR_EGO && "
                f"getObjectOwner({recipe.second_id}) == VAR_EGO) {{\n"
                f"{indent}    setObjectOwner({recipe.first_id},0);\n"
                f"{indent}    setObjectOwner({recipe.second_id},0);\n"
                f"{indent}    if(getObjectOwner({recipe.result_id}) != VAR_EGO) "
                f"pickupObject({recipe.result_id},{asset_room});\n"
                + object_state_code(room_asset, recipe.result_id, 0, indent + "    ")
                + f"{indent}}}\n")

    def move_object_code(hotspot, x, y, indent):
        # Mark the old strips for redraw before drawObjectAt changes the position.
        owner, foreign, _ = hotspot.partition("::")
        load = f"{indent}loadFlObject({hotspot},{owner});\n" if foreign else ""
        return (load + f"{indent}setObjectState({hotspot},0);\n"
                f"{indent}drawObjectAt({hotspot},{x // 8},{y // 8});\n"
                + refresh_object_children(room_asset, hotspot, indent))

    def stamp_object_code(step, indent):
        clear = f"{indent}setObjectState({step.hotspot_id},0);\n" if step.position is not None else ""
        return (clear + f"{indent}{step.scummc()}\n"
                + refresh_object_children(room_asset, step.hotspot_id, indent))

    def remove_prop_code(target, indent):
        present = room_object_membership_expression(target, True)
        # Portable props have no authored object scripts with overrides.
        # Mark their old pixels dirty without changing the shared object state.
        return (f"{indent}if ({present}) {{\n"
                f"{indent}    stopObjectScript({target});\n"
                f"{indent}    setObjectState({target},getObjectState({target}));\n"
                f"{indent}    nukeFlObjects(0,{target},{target});\n"
                f"{indent}}}\n")

    def room_midi(sound):
        asset = next((asset for asset in music_assets if asset.id == sound), None)
        if asset is None:
            raise ValueError("Music cue requires the assigned MIDI asset")
        return asset.midi

    def native_music_loop(step):
        sound = room_asset.music_id
        if isinstance(step, ClearMusicLoopStep):
            return f"imPlayerClearLoop({sound});"
        args = ", ".join(map(str, music_loop_arguments(step, room_midi(sound))))
        return f"imPlayerSetLoop({sound}, {args});"

    def native_score_position(step):
        track = step.music_id if step.music_id is not None else room_asset.music_id
        (beat, tick), = music_beat_coordinates(room_midi(track), step.beat)
        return music_symbol(track), beat, tick

    def native_music_position(step):
        sound, beat, tick = native_score_position(step)
        command = "imPlayerJump" if step.operation == "jump" else "imPlayerScan"
        return f"{command}({sound}, 0, {beat}, {tick});"

    def native_music_wait(step):
        sound, beat, tick = native_score_position(step)
        # v6 queues soundKludge commands; flush before reading VAR_SOUNDRESULT.
        # Release if the active playback pass ends or rewinds, never busy-wait.
        return f"""            ASMusicPreviousBeat = 0;
            ASMusicPreviousTick = 0;
            while (1) {{
                imPlayerGetParam({sound}, 7, 0);
                soundKludge([-1]);
                ASMusicWaitBeat = VAR_SOUNDRESULT;
                if (ASMusicWaitBeat <= 0 || ASMusicWaitBeat < ASMusicPreviousBeat) break;
                imPlayerGetParam({sound}, 8, 0);
                soundKludge([-1]);
                if (VAR_SOUNDRESULT < 0) break;
                if (ASMusicWaitBeat > {beat} || (ASMusicWaitBeat == {beat} && VAR_SOUNDRESULT >= {tick})) break;
                if (ASMusicWaitBeat == ASMusicPreviousBeat && VAR_SOUNDRESULT < ASMusicPreviousTick) break;
                ASMusicPreviousBeat = ASMusicWaitBeat;
                ASMusicPreviousTick = VAR_SOUNDRESULT;
                breakScript();
            }}
"""

    def tracks_ordered_music(sequence):
        return sequence.skippable and any(isinstance(step, (SampleMusicStatusStep, SampleMusicQueueStep, QueueMusicStartStep, ClearMusicQueueStep, StopAllMusicStep,
                                                               ReadMasterMusicLevelStep, SetMasterMusicLevelStep, MusicPartStep, MusicPlaybackStep, *MUSIC_GROUP_STEP_TYPES))
                                          for step in sequence.steps)

    def is_ordered_music_action(step):
        return (isinstance(step, (MusicCueStep, MusicLevelStep, MusicLoopStep, ClearMusicLoopStep, QueueMusicStartStep, ClearMusicQueueStep, StopAllMusicStep, SetMasterMusicLevelStep, MusicPartStep, MusicPlaybackStep, *MUSIC_GROUP_STEP_TYPES))
                or isinstance(step, MusicPositionStep) and step.operation != "wait")

    def pending_music_positions(sequence):
        if not sequence.skippable or tracks_ordered_music(sequence):
            return {}
        ambient = getattr(room_asset, "music_id", None)
        positions, playback = {}, {}
        default_playing = True  # A score may have been started by another interaction.
        for i, step in enumerate(sequence.steps):
            if isinstance(step, MusicCueStep):
                if step.music_id is None and step.operation == "stop":
                    positions.clear()
                    playback.clear()
                    default_playing = False
                else:
                    track = step.music_id if step.music_id is not None else ambient
                    playback[track] = step.operation == "start"
                    positions.pop(track, None)
            elif isinstance(step, MusicPositionStep) and step.operation != "wait":
                track = step.music_id if step.music_id is not None else ambient
                if playback.get(track, default_playing):
                    positions[track] = i
        # The verb can commit these final per-track seeks in order using one
        # ordinal, even when it operates on more than one score.
        return {index: ordinal for ordinal, index in enumerate(sorted(positions.values()), 1)}

    def rename_actor_code(actor, name, indent):
        from .scumm_room_notice import room_notice_literal
        literal = room_notice_literal(name, voice_charset.byte_for if voice_charset else None)
        return (f"{indent}setCurrentActor({actor});\n"
                f"{indent}setActorName({literal});\n"
                f"{indent}setCurrentActor(VAR_EGO);\n")

    def rename_object_code(hotspot, name):
        from .scumm_assets import _scumm_string, runtime_object_name_symbol
        names = (runtime_object_names or {}).get(hotspot)
        prefix = (f"{runtime_object_name_symbol(room_name, hotspot)} = {names.index(name) + 1}; "
                  if names else "")
        return f"{prefix}setObjectName({hotspot},{_scumm_string(name)});"

    def native_bounded_wait(seconds, pending):
        # VAR_TIMER reports the native 60 Hz ticks since the last frame.
        return f"""            ASAnimationWaitLeft = {seconds} * 60;
            while (ASAnimationWaitLeft > 0 && {pending}) {{
                breakScript();
                ASAnimationWaitLeft -= VAR_TIMER;
            }}
"""

    def tracks_ordered_camera(sequence):
        return sequence.skippable and any(isinstance(step, CameraScrollRangeStep)
                                          or (isinstance(step, (PanCameraStep, SetCameraStep)) and isinstance(step.x, str))
                                          for step in sequence.steps)

    def tracks_named_motion(sequence):
        # A stop observes the current point, not the previous walk destination.
        # Escape must preserve action order instead of teleporting to that destination.
        return sequence.skippable and (tracks_ordered_camera(sequence)
            or (any(actor_state_subject(source) for source in decision_sources(sequence.steps))
                and any(isinstance(step, (MoveActorStep, WalkActorStep, TransferActorZClipStep))
                        for step in sequence.steps))
            or any(isinstance(step, (WalkActorTargetStep, FaceActorTargetStep, PlaceActorAtObjectStep,
                                  StopActorStep, ActorLeaveStep, ActorResetStep, QueuedActorTurnStep, ActorTurnPolicyStep, ActorPathPolicyStep,
                                  SampleRoomPositionStep, SavedActorPositionStep, RemovePlacedPropStep))
                for step in sequence.steps))

    ordered_motion = (MoveActorStep, SavedActorPositionStep, TransferActorZClipStep, WalkActorStep, WalkActorTargetStep,
                      StopActorStep, ActorLeaveStep, ActorResetStep, QueuedActorTurnStep, ActorTurnPolicyStep, ActorPathPolicyStep, WaitActorStep, MoveObjectStep, StampRoomObjectStep, RemovePlacedPropStep, ObjectStateStep, PickupObjectStep,
                      InventoryHandoffStep, CombineInventoryStep, ActorWalkPaceStep, ActorScaleStep,
                      ActorCostumeStep, ActorMovementAnimationStep, FaceActorStep,
                      FaceActorTargetStep, PlaceActorAtObjectStep)

    ordered_branch_object_steps = (ObjectClassStep, MoveObjectStep, StampRoomObjectStep, ObjectStateStep,
                                   PickupObjectStep, InventoryHandoffStep, CombineInventoryStep)

    def tracks_branch_objects(sequence):
        return sequence.skippable and (
            any(game_state_expression(operand) is not None for operand in decision_sources(sequence.steps))
            or any(isinstance(child, ObjectStateStep)
                   for branch in sequence.steps if isinstance(branch, (BranchCue, CueCases))
                   for child in walk_cue_actions((branch,))))

    # Full resets and the settings they clear are ordered together on Escape.
    # Otherwise a final-setting replay could undo the reset, e.g. restoring
    # a height or force-clip that appeared before it.
    reset_settings = (ActorDrawLayerStep, ActorElevationStep, ActorZClipStep, ActorShadowStep,
                      ActorTalkColorStep, ActorTalkPositionStep, ActorAnimationCadenceStep)

    def has_full_reset(sequence, actor):
        return any(isinstance(item, ActorResetStep) and item.actor_id == actor
                   and item.mode != "animation_roles" for item in sequence.steps)

    def ordered_reset_setting(sequence, step):
        return isinstance(step, reset_settings) and has_full_reset(sequence, step.actor_id)

    ordered_camera = (FollowActorCameraStep, PanCameraStep, SetCameraStep, CameraScrollRangeStep, WaitCameraStep)

    palette_steps = (RoomColor, RoomLight, RoomPaletteTransfer, RoomPaletteSwitch, RoomPaletteTransition, RoomShadowStep)

    def tracks_live_palette(sequence):
        return sequence.skippable and any(isinstance(step, (RoomPaletteTransfer, RoomShadowStep)) for step in sequence.steps)

    def action_image_source(step, sequence, indent):
        verb = next(item for item in project_verbs if item.id == step.verb)
        if step.object_id is None:
            if action_labels is not None and verb.id in action_labels.names:
                names = action_labels.base(verb.id, None)
            else:
                label = room_notice_literal(verb.label, voice_charset.byte_for if voice_charset else None)
                names = (f"setVerbName({label});",)
            commands = (f"setCurrentVerb({verb.id});", "setVerbOff();", "redrawVerb();",
                        *names, f"setVerbXY({verb.x},{verb.y});",
                        *(("verbCenter();",) if verb.centered else ()))
        else:
            obj = next(item for item in room_asset.hotspots if item.id == step.object_id)
            bottom = sequence.playfield_bounds[1] if sequence.playfield_bounds is not None else 144
            commands = step.image_commands(verb.x, verb.y, obj.width, obj.height, bottom,
                                           rebuild=text_slots.before_image(verb.id))
            if action_labels is not None:
                commands = (*commands, *action_labels.override(verb.id))
        commands = (*commands, *verb_visibility_commands(verb.id, "verbsOn"), "redrawVerb();")
        localized = action_labels is not None and verb.id in action_labels.names
        if verb.id in text_slots.verbs or localized:
            condition = (text_slots.active(verb.id) if verb.id in text_slots.verbs
                         else action_labels.state(verb.id))
            if verb.id in action_bar_verbs:
                condition += f" && !ASRemovedActionSlot[{verb.id}]"
            return (f"{indent}if({condition}) {{\n"
                    + "".join(indent + "    " + command + "\n" for command in commands) + indent + "}\n")
        if verb.id not in action_bar_verbs:
            return "".join(indent + command + "\n" for command in commands)
        return (f"{indent}unless(ASRemovedActionSlot[{verb.id}]) {{\n"
                + "".join(indent + "    " + command + "\n" for command in commands)
                + indent + "}\n")

    def instructions_for(sequence, final_positions, track_variables, track_motion, track_palette, restore):
        track_verbs = tracks_verb_snapshots(sequence)
        track_camera = tracks_ordered_camera(sequence)
        track_music = tracks_ordered_music(sequence)
        track_branch_objects = tracks_branch_objects(sequence)
        track_cursor = track_variables and any(isinstance(step, ObjectImageCursorStep) for step in sequence.steps)
        instructions = []
        pending = []
        for index, step in enumerate(sequence.steps):
            start = len(instructions)
            branch_override = None
            if isinstance(step, (ChangeRoomStep, SwitchPlayerStep, EndGameStep, RestartGameStep, ScriptedCheckpointStep)):
                continue  # Terminal actions run only after the native cutscene/override has ended.
            if isinstance(step, GameplayControlStep):
                instructions.append(f"            {gameplay_control_action(step)}\n")
            elif isinstance(step, PauseGameStep):
                instructions.append("            pauseGame();\n")
            elif isinstance(step, ScreenOverlayStep):
                instructions.append(show_screen_overlay(step.symbol, step.x, step.y, step.seconds,
                                    "            ", width=step.width, height=step.height,
                                    timer="ASAnimationWaitLeft",
                                    return_bounds=(sequence.playfield_bounds or (0, 144))
                                    if step.is_fullscreen else None))
            elif isinstance(step, (TextCharsetStep, TextCharsetColorsStep)):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, DrawScreenRectangleStep):
                instructions.append(f"            {step.scummc(sequence.playfield_bounds)}\n")
            elif isinstance(step, ObjectImageCursorStep):
                instructions.extend(f"            {line}\n" for line in step.scummc(
                    inventory_rooms or (room_asset,), room_name, sequence.playfield_bounds))
            elif isinstance(step, PlayfieldCursorStep):
                instructions.extend(f"            {line}\n" for line in step.scummc(sequence.playfield_bounds))
            elif isinstance(step, RestoreProjectCursorStep):
                instructions.append("            ResRoom::ASRestoreProjectCursor();\n")
            elif isinstance(step, RoomPreloadStep):
                instructions.append(f"            loadRoom({step.room});\n")
            elif isinstance(step, RoomProtectionStep):
                instructions.append(f"            {step.operation}Room({step.room});\n")
            elif isinstance(step, RoomEvictionHintStep):
                instructions.append(f"            nukeRoom({step.room});\n")
            elif isinstance(step, RemapSharedRoomRouteStep):
                instructions.append(f"            {remap_room_route(step.route_id, step.room, shared_route_aliases)}\n")
            elif isinstance(step, AnimateActorStep):
                actor = actors_by_id[step.actor_id]
                animation = next(item for item in costumes_by_name[actor.costume].animations
                                 if item.name == step.animation)
                instructions.append(f"            if (getActorRoom({actor.id}) == VAR_ROOM) {{\n"
                                    f"                animateActor({actor.id},{animation.index});\n"
                                    "            }\n")
            elif isinstance(step, (BranchCue, CueCases)):
                if timed_interaction_branch(step):
                    ordinary, branch_override = timed_branch_source(
                        step, "            ", interaction_branch_condition, interaction_value_branch,
                        interaction_branch_wait, skippable=sequence.skippable, case_symbol=interaction_case_symbol)
                    instructions.append(ordinary)
                else:
                    instructions.append(interaction_value_branch(step, "            "))
            elif isinstance(step, SetGameVariableStep):
                instructions.append(f"            {variable_assignment(step)}\n")
            elif isinstance(step, SampleCalendarValueStep):
                instructions.append(f"            {sample_calendar_value(step)}\n")
            elif isinstance(step, (SampleScreenActionStep, SamplePlayfieldPixelStep, SampleActionPositionStep, SamplePaletteColorStep, SampleActorApproachWidthStep, SampleGameStateStep)):
                # Live display state is sampled only when the step really runs.
                if isinstance(step, SamplePlayfieldPixelStep):
                    query = step.expression(sequence.playfield_bounds)
                elif isinstance(step, (SampleActionPositionStep, SamplePaletteColorStep, SampleActorApproachWidthStep, SampleGameStateStep)):
                    query = step.scummc()
                else:
                    query = "getVerbAt(VAR_MOUSE_X,VAR_MOUSE_Y)"
                assignment = f"{game_value_expression(step.name)} = {query};"
                if bounds := valid_list_index(step.name):
                    assignment = f"if ({bounds}) {{ {assignment} }}"
                instructions.append(f"            {assignment}\n")
            elif isinstance(step, HeldKeySample):
                assignment = f"{game_value_expression(step.name)} = {step.scummc()};"
                bounds = valid_list_index(step.name)
                instructions.append(f"            if ({bounds}) {{ {assignment} }}\n" if bounds
                                    else f"            {assignment}\n")
            elif isinstance(step, SetActorApproachWidthStep):
                instructions.extend(f"            {line}\n" for line in step.scummc())
            elif isinstance(step, ActorLocalWriteStep):
                commands = " ".join(step.ref.write(step.value))
                instructions.append(f"            {commands}\n")
            elif isinstance(step, ActorLocalReadStep):
                assignment = f"{game_value_expression(step.name)} = {step.ref.read()};"
                if bounds := valid_list_index(step.name):
                    assignment = f"if ({bounds}) {{ {assignment} }}"
                instructions.append(f"            {assignment}\n")
            elif isinstance(step, (SampleRoomBoxStep, SampleActorAtPoint)):
                query = (step.query.scummc(len(room_asset.walkboxes)) if isinstance(step, SampleRoomBoxStep)
                         else step.scummc(room_asset.geometry.room_width, room_asset.geometry.room_height))
                assignment = f"{game_value_expression(step.name)} = {query};"
                guards = [f"{asset_room} == {room_name}"]
                if bounds := valid_list_index(step.name):
                    guards.append(bounds)
                condition = " && ".join(guards)
                instructions.append(f"            if ({condition}) {{ {assignment} }}\n")
            elif isinstance(step, SampleRoomPositionStep):
                instructions.append(f"            {sample_room_position(step)}\n")
            elif isinstance(step, (CalculateGameValueStep, CalculateWithNamedFormula)):
                instructions.append(f"            {step.scummc(game_value_expression, valid_list_index)}\n")
            elif isinstance(step, MeasureGameValueGapStep):
                instructions.append(f"            {measure_gap_assignment(step)}\n")
            elif isinstance(step, SelectGameValueStep):
                instructions.append(f"            {select_value_assignment(step)}\n")
            elif isinstance(step, ShuffleStateListStep):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, ObjectClassStep):
                value = step.class_id | (128 if step.enabled else 0)
                instructions.append(f"            setObjectClass({step.hotspot_id},[{value}]);\n")
            elif isinstance(step, RemovePlacedPropStep):
                instructions.append(remove_prop_code(step.target, "            "))
            elif isinstance(step, StampRoomObjectStep):
                instructions.append(stamp_object_code(step, "            "))
            elif isinstance(step, MoveObjectStep):
                instructions.append(move_object_code(step.hotspot_id, step.x, step.y, "            "))
            elif isinstance(step, RenameActorStep):
                instructions.append(rename_actor_code(step.actor_id, step.name, "            "))
            elif isinstance(step, RenameObjectStep):
                instructions.append(f"            {rename_object_code(step.hotspot_id, step.name)}\n")
            elif isinstance(step, ObjectStateStep):
                instructions.append(object_state_code(room_asset, step.hotspot_id, step.state, "            "))
            elif isinstance(step, (PickupObjectStep, InventoryHandoffStep, CombineInventoryStep)):
                instructions.append(inventory_action(step, "            "))
            elif isinstance(step, DelayStep):
                instructions.append(f"            {_native_delay_source(step.seconds)}\n")
            elif isinstance(step, WaitScriptUpdates):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, TimedObjectStateStep):
                name, _ = timers[step.hotspot_id]
                guard = f"            if(getObjectState({step.hotspot_id}) == {step.active_state}) "
                if restore:
                    guard += "{\n" + "".join("    " + line for line in restore.splitlines(True)) + "                return;\n            }\n"
                else:
                    guard += "return;\n"
                instructions.extend((
                    guard,
                    f"            stopScript({name});\n",
                    object_state_code(room_asset, step.hotspot_id, step.active_state, "            "),
                    f"            {name}();\n",
                ))
            elif isinstance(step, SavedActorPositionStep):
                instructions.append(actor_saved_position_code(step))
            elif isinstance(step, MoveActorStep):
                instructions.append(f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n"
                                    f"                putActorAt({step.actor_id}, {step.x}, {step.y}, {room_name});\n"
                                    "            }\n")
            elif isinstance(step, TransferActorZClipStep):
                instructions.extend((f"            putActorAt({step.actor_id}, {step.x}, {step.y}, {step.room});\n",
                                     f"            setCurrentActor({step.actor_id});\n",
                                     f"            setActorZClip({transfer_plane(step)});\n",
                                     "            setCurrentActor(VAR_EGO);\n"))
            elif isinstance(step, ActorLeaveStep):
                instructions.append(step.scummc("            "))
            elif isinstance(step, (WalkActorStep, WaitActorStep, StopActorStep)):
                instructions.append(actor_move_action(step, "            "))
            elif isinstance(step, WalkActorTargetStep):
                instructions.append(walk_actor_target_source(step, "            "))
            elif isinstance(step, FaceActorTargetStep):
                instructions.extend(face_actor_target_source(step, "            "))
            elif isinstance(step, PlaceActorAtObjectStep):
                instructions.append(place_actor_at_object_source(step, room_name, "            ",
                                                                 resource_room=bool(shared_route_aliases)))
            elif isinstance(step, QueuedActorTurnStep):
                instructions.append(f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n")
                instructions.extend(f"                {line}\n" for line in (*step.scummc(), "setCurrentActor(VAR_EGO);"))
                instructions.append("            }\n")
            elif isinstance(step, (ActorResetStep, ActorTurnPolicyStep, ActorPathPolicyStep)):
                instructions.extend(f"            {line}\n" for line in (*step.scummc(), "setCurrentActor(VAR_EGO);"))
            elif isinstance(step, WaitActorDrawIdleStep):
                watch = draw_waits[id(sequence), index]
                instructions.append(f"            if (!isScriptRunning({watch})) {watch}();\n"
                                    f"            while (isScriptRunning({watch})) breakScript();\n")
            elif isinstance(step, WaitRoomObjectStep):
                instructions.append(native_bounded_wait(step.timeout_seconds, f"isRoomScriptRunning({step.object_id})"))
            elif isinstance(step, WaitAnimationMarkerStep):
                pending = native_predicate_source(ActorAnimationCountPredicate(step.actor_id, "<", step.marker),
                                                  (), actor_ids=actors_by_id)
                instructions.append(native_bounded_wait(step.timeout_seconds, pending))
            elif isinstance(step, FollowActorCameraStep):
                actor = step.actor_symbol
                instructions.append(f"            if (getActorRoom({actor}) == VAR_ROOM) {{\n"
                                    f"                cameraFollowActor({actor});\n"
                                    "            }\n")
            elif isinstance(step, (PanCameraStep, SetCameraStep)):
                camera_command = "panCameraTo" if isinstance(step, PanCameraStep) else "setCameraAt"
                if isinstance(step.x, str):
                    x = game_value_expression(step.x)
                    limit = f"if ({x} >= 0 && {x} < {room_asset.geometry.room_width}) {camera_command}({x});"
                    bounds = valid_list_index(step.x)
                    code = f"if ({bounds}) {{ {limit} }}" if bounds else limit
                    instructions.append(f"            {code}\n")
                else:
                    instructions.append(f"            {camera_command}({step.x});\n")
            elif isinstance(step, CameraScrollRangeStep):
                if step.left is None:
                    geometry = room_asset.geometry
                    half_view = geometry.viewport_width // 2
                    left, right = half_view, geometry.room_width - half_view
                else:
                    left, right = step.left, step.right
                instructions.append(f"            setRoomScroll({left}, {right});\n")
            elif isinstance(step, WaitCameraStep):
                instructions.append("            waitForCamera();\n")
            elif isinstance(step, ActorZClipStep):
                instructions.extend((f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n",
                                     f"                setCurrentActor({step.actor_id});\n",
                                     f"                setActorZClip({interaction_plane(step)});\n",
                                     # V6 forceClip does not invalidate the costume.
                                     f"                setActorElevation(getActorElevation({step.actor_id}) + 1);\n",
                                     f"                setActorElevation(getActorElevation({step.actor_id}) - 1);\n",
                                     "                setCurrentActor(VAR_EGO);\n",
                                     "            }\n"))
            elif isinstance(step, (ActorScaleStep, ActorWalkPaceStep, ActorAnimationCadenceStep, ActorElevationStep)):
                instructions.append(actor_setting_code(step, "            "))
            elif isinstance(step, ActorMovementAnimationStep):
                instructions.append(movement_animation_code(step, "            "))
            elif isinstance(step, ActorCostumeStep):
                instructions.append(costume_change(step, "            "))
            elif isinstance(step, CostumePreloadStep):
                instructions.append(f"            loadCostume(ResRoom::{step.costume}Cost);\n")
            elif isinstance(step, CostumeProtectionStep):
                instructions.append(f"            {step.operation}Costume(ResRoom::{step.costume}Cost);\n")
            elif isinstance(step, CostumeEvictionHintStep):
                instructions.append(f"            nukeCostume(ResRoom::{step.costume}Cost);\n")
            elif isinstance(step, ActorPaletteStep):
                color = 255 if step.color is None else step.color
                instructions.extend((f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n",
                                     f"                setCurrentActor({step.actor_id});\n",
                                     f"                setActorPalette({step.slot},{color});\n",
                                     "                setCurrentActor(VAR_EGO);\n",
                                     "            }\n"))
            elif isinstance(step, (ActorShadowStep, ActorDrawLayerStep, ActorTalkColorStep, ActorTalkPositionStep)):
                if isinstance(step, ActorShadowStep):
                    command = step.scummc()[1]
                elif isinstance(step, ActorDrawLayerStep):
                    command = f"setActorLayer({step.layer});"
                elif isinstance(step, ActorTalkColorStep):
                    command = f"setActorTalkColor({step.color});"
                else:
                    command = f"setActorTalkPos({step.x},{step.y});"
                instructions.extend((f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n",
                                     f"                setCurrentActor({step.actor_id});\n",
                                     f"                {command}\n",
                                     "                setCurrentActor(VAR_EGO);\n",
                                     "            }\n"))
            elif isinstance(step, FaceActorStep):
                direction = actor_facing_angle(step.direction)
                instructions.extend((f"            if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n",
                                     f"                setCurrentActor({step.actor_id});\n",
                                     f"                setActorDirection({direction});\n",
                                     "                setCurrentActor(VAR_EGO);\n",
                                     "            }\n"))
            elif isinstance(step, ScreenFadeStep):
                command = "fadeIn" if step.direction == "in" else "fadeOut"
                instructions.append(f"            {command}({step.effect});\n")
            elif isinstance(step, ScreenTransitionStep):
                option = room_transition_argument(step.incoming, step.outgoing)
                instructions.append(f"            screenEffect({option});\n")
            elif isinstance(step, ScreenShakeStep):
                instructions.append("            setShakeOn();\n" if step.operation == "start"
                                    else "            setShakeOff();\n")
            elif isinstance(step, RoomCycleSpeed):
                if room_asset is None:
                    raise ValueError("Cycle control requires the native room context.")
                instructions.append(f"            {cycle_speed_scummc(step, room_asset.palette_cycles)}\n")
            elif isinstance(step, palette_steps):
                instructions.append(f"            {palette_command(step)}\n")
            elif isinstance(step, MusicCueStep):
                if step.music_id is not None:
                    target = music_symbol(step.music_id)
                    command = start_named_track(target) if step.operation == "start" else f"imStopSound({target});"
                    instructions.append(f"            {command}\n")
                else:
                    instructions.append(f"            startMusic({room_asset.music_id});\n"
                                        if step.operation == "start" else "            stopMusic();\n")
            elif isinstance(step, StopOtherScriptsStep):
                instructions.append("            killAllScriptsExceptCurrent();\n")
            elif isinstance(step, StopAllMusicStep):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, ClearMusicQueueStep):
                instructions.append("            imClearQueue(); soundKludge([-1]);\n")
            elif isinstance(step, QueueMusicStartStep):
                source, target = music_symbol(step.source), music_symbol(step.music_id)
                marker = music_markers[step.source, step.beat]
                instructions.append(f"            loadSound({target});\n"
                                    f"            imQueueTrigger({source}, {marker});\n"
                                    f"            imQueueCommand(8, {target}, 0, 0, 0, 0, 0);\n"
                                    "            imQueueCommand(-1, 0, 0, 0, 0, 0, 0);\n"
                                    "            soundKludge([-1]);\n")
            elif isinstance(step, (ReadMasterMusicLevelStep, SetMasterMusicLevelStep)):
                ref = step.name if isinstance(step, ReadMasterMusicLevelStep) else step.value
                commands = master_music_commands(step, game_value_expression)
                if isinstance(ref, str) and (bounds := valid_list_index(ref)) is not None:
                    commands = (f"if ({bounds}) {{", *("    " + command for command in commands), "}")
                instructions.extend(f"            {command}\n" for command in commands)
            elif isinstance(step, (SampleMusicStatusStep, SampleMusicQueueStep)):
                command = (f"imQueryQueue({MUSIC_QUEUE_QUERIES[step.query][1]})" if isinstance(step, SampleMusicQueueStep)
                           else f"imGetSoundStatus({music_symbol(step.music_id)})")
                query = f"{command}; soundKludge([-1]); {game_value_expression(step.name)} = VAR_SOUNDRESULT;"
                if (bounds := valid_list_index(step.name)) is not None:
                    query = f"if ({bounds}) {{ {query} }}"
                instructions.append(f"            {query}\n")
            elif isinstance(step, MusicPlaybackStep):
                instructions.append(f"            {music_playback_command(step, music_symbol)}\n")
            elif isinstance(step, MusicPartStep):
                instructions.append(f"            {music_part_command(step, music_symbol)}\n")
            elif isinstance(step, MUSIC_GROUP_STEP_TYPES):
                instructions.append(f"            {music_group_command(step, music_groups, music_symbol)}\n")
            elif isinstance(step, MusicLevelStep):
                command = (named_level(step) if step.music_id is not None else
                           f"imPlayerFade({room_asset.music_id}, {step.native_volume}, {step.centiseconds});")
                instructions.append(f"            {command}\n")
            elif isinstance(step, MusicPositionStep) and step.operation == "wait":
                instructions.append(native_music_wait(step))
            elif isinstance(step, MusicPositionStep):
                instructions.append(f"            {native_music_position(step)}\n")
                if index in final_positions:
                    instructions.append(f"            ASMusicPositionDone = {final_positions[index]};\n")
            elif isinstance(step, (MusicLoopStep, ClearMusicLoopStep)):
                instructions.append(f"            {native_music_loop(step)}\n")
            elif isinstance(step, RoomCueStep):
                if step.await_result:
                    result = await_cue_result(step, "            ", skippable=sequence.skippable)
                    if sequence.skippable:
                        result, branch_override = result
                    instructions.append(result)
                elif step.operation in SCRIPT_CACHE_OPCODES:
                    opcode = SCRIPT_CACHE_OPCODES[step.operation]
                    instructions.append(f"            {opcode}({cue_symbols[step.cue_id]});\n")
                elif step.operation == "start":
                    instructions.append(start_cue(step.cue_id, "            ", step.argument_bindings,
                                                  result_target=step.result_target))
                elif step.operation == "wait":
                    instructions.append(native_bounded_wait(step.timeout_seconds, f"isScriptRunning({cue_symbols[step.cue_id]})"))
                else:
                    instructions.append(cancel_cue(step.cue_id, "            "))
            elif isinstance(step, StopRoomObjectStep):
                instructions.append(room_object_stop_source(step, "            "))
            elif isinstance(step, StartRoomObjectStep):
                instructions.append(room_object_start_source(step, "            "))
            elif isinstance(step, SoundEffectStep):
                instructions.append(f"            {step.operation}Sound({step.sound_id});\n")
            elif isinstance(step, RoomActionImageStep):
                instructions.append(action_image_source(step, sequence, "            "))
            elif isinstance(step, (ActionBarSlotStep, ActionBarPositionStep)):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, VerbSnapshotStep):
                instructions.append(step.scummc("            ", text_slots, action_labels))
            elif isinstance(step, SetCaptionValueStep):
                commands = step.scummc(voice_charset.byte_for if voice_charset else None)
                instructions.append(f"            {commands}\n")
            elif isinstance(step, CopyGlyphCodeStep):
                width = len(step.source.source_values(state_lists, state_grids))
                instructions.extend(f"            {line}\n" for line in
                                    glyph_code_copy_commands(step.source, width, step.name))
            elif isinstance(step, ClearCaptionValueStep):
                instructions.append(f"            {step.scummc()}\n")
            elif isinstance(step, ApplyCaptionValueStep):
                label_state = () if action_labels is None else action_labels.override(step.verb)
                commands = " ".join((*step.scummc(step.verb in graphic_verbs), *label_state))
                if step.verb in action_bar_verbs:
                    commands = f"unless (ASRemovedActionSlot[{step.verb}]) {{ {commands} }}"
                instructions.append(f"            {commands}\n")
            elif isinstance(step, VerbPresentationStep):
                instructions.append(emit_verb_presentation(step, "            ",
                                    voice_charset.byte_for if voice_charset else None,
                                    graphic_verbs=graphic_verbs, text_slots=text_slots,
                                    action_labels=action_labels))
            elif isinstance(step, RoomNoticeStep):
                instructions.append(emit_room_notice(step, "            ",
                                                     voice_charset.byte_for if voice_charset else None,
                                                     palette=room_asset.palette if room_asset else None,
                                                     live_name=live_name,
                                                     value_symbol=(game_variable_symbol(step.value_name)
                                                                   if step.value_name is not None else None)))
            elif isinstance(step, VoiceLineStep):
                if step.thought:
                    literal = room_notice_literal(step.text, voice_charset.byte_for if voice_charset else None)
                    if step.placement is not None:
                        instructions.append(emit_positioned_speech(
                            step.placement, step.actor_id, literal, "            ", thought=True))
                        continue
                    begin = f"actorPrintBegin({step.actor_id})" if step.actor_id else "egoPrintBegin()"
                    instructions.append(f"            {begin};\n"
                                        "            actorPrintOverhead();\n"
                                        "            actorPrintMumble();\n"
                                        f"            actorPrint({literal});\n"
                                        "            waitForMessage();\n"
                                        f"            {begin};\n")
                    continue
                # The dialogue message owns the subtitle lifetime; the VOC
                # plays alongside it and is stopped once the message ends.
                def line(sound_id, value, indent, native_mouth_ticks=None):
                    if voice_charset is None:
                        from .scumm_assets import _scumm_string
                        literal = _scumm_string(value)
                    else:
                        from .localization import encode_scumm_literal
                        literal = encode_scumm_literal(value, voice_charset)
                    if native_mouth_ticks is not None:
                        resource = room_voices.get((sound_id,native_mouth_ticks))
                        if resource is None:
                            raise ValueError(f"{room_name}: Native Sprachressource ist nicht geplant.")
                        return emit_classic_voice_line(resource, step.actor_id, literal, indent, step.placement)
                    say = (f"actorSay({step.actor_id},{literal})" if step.actor_id
                           else f"egoSay({literal})")
                    speech = (emit_positioned_speech(step.placement, step.actor_id, literal, indent)
                              if step.placement is not None else f"{indent}{say};\n{indent}waitForMessage();\n")
                    return ((f"{indent}startSound({sound_id});\n" if sound_id is not None else "")
                            + speech
                            + (f"{indent}stopSound({sound_id});\n" if sound_id is not None else ""))

                if step.variants:
                    for variant in step.variants:
                        code = int.from_bytes(variant.language.encode("ascii"), "big")
                        instructions.append(f"            if(GameLanguage == {code}) {{\n"
                                            + line(variant.sound_id, variant.text, "                ",
                                                   variant.native_mouth_ticks)
                                            + "            } else ")
                    instructions.append("{\n" + line(step.sound_id, step.text, "                ",
                                                        step.native_mouth_ticks)
                                        + "            }\n")
                else:
                    instructions.append(line(step.sound_id, step.text, "            ", step.native_mouth_ticks))
            else:
                raise ValueError("Unsupported native interaction step")
            if ((track_variables and isinstance(step, (BranchCue, CueCases, GameplayControlStep, TextCharsetStep, TextCharsetColorsStep, RemapSharedRoomRouteStep, SetGameVariableStep, CalculateGameValueStep, CalculateWithNamedFormula, SelectGameValueStep, MeasureGameValueGapStep, ShuffleStateListStep,
                                                     SampleGameStateStep, SampleRoomPositionStep, SampleCalendarValueStep, SampleScreenActionStep, SamplePaletteColorStep, SampleMusicStatusStep, SampleMusicQueueStep, ReadMasterMusicLevelStep,
                                                     SetCaptionValueStep, CopyGlyphCodeStep, ClearCaptionValueStep, ApplyCaptionValueStep, SetActorApproachWidthStep, SampleActorApproachWidthStep)))
                    or (track_variables and (ordered_control_cue(step)
                        or (isinstance(step, RoomCueStep) and step.await_result)
                        or (isinstance(step, ObjectStateStep) and step.is_remote)
                        or (isinstance(step, RoomCueStep) and step.operation in SCRIPT_CACHE_OPCODES)))
                    or (track_verbs and isinstance(step, (VerbSnapshotStep, VerbPresentationStep, ActionBarSlotStep, RoomActionImageStep)))
                    or (track_music and is_ordered_music_action(step))
                    or (track_motion and (isinstance(step, ordered_motion) or ordered_reset_setting(sequence, step)))
                    or (track_branch_objects and isinstance(step, ordered_branch_object_steps))
                    or (track_cursor and isinstance(step, (ObjectImageCursorStep, RestoreProjectCursorStep)))
                    or (track_palette and isinstance(step, palette_steps))
                    or (track_camera and isinstance(step, ordered_camera))):
                actions = instructions[start:]
                del instructions[start:]
                # A cut during the native turn wait must not pick a new target.
                for action in (actions if isinstance(step, FaceActorTargetStep) else ["".join(actions)]):
                    # An observed status must see preceding start/stop on Escape too.
                    # Retain the existing instant level semantics when skipping.
                    if track_music and isinstance(step, MusicLevelStep):
                        immediate = (named_level(step, instant=True) if step.music_id is not None else
                                     f"imPlayerFade({room_asset.music_id}, {step.native_volume}, 0);")
                        pending.append((f"            {immediate}\n", step))
                    elif track_palette and isinstance(step, RoomPaletteTransition):
                        settled = "".join(f"            {line}\n" for line in step.settle_commands(room_asset.palette_sets))
                        pending.append((settled, step))
                    else:
                        pending.append((branch_override if branch_override is not None else action, step))
                    instructions.extend((action, f"            ASCommittedSteps = {len(pending)};\n"))
        return "".join(instructions), pending

    def has_fullscreen_shot(sequence):
        return any(isinstance(step, ScreenOverlayStep) and step.is_fullscreen
                   for step in sequence.steps)

    def scene_channels(sequence):
        fullscreen_shot = has_fullscreen_shot(sequence)
        return tuple((channel, name) for channel, name, enabled in (
            ("Input", "softUserPut", sequence.block_input or sequence.pause_background
             or sequence.playfield_bounds is not None or fullscreen_shot),
            ("Pointer", "softCursor", sequence.hide_cursor or fullscreen_shot),
        ) if enabled)

    def playable_sequence(sequence):
        before_inspection, after_inspection = "", ""
        if native_inspection is not None and sequence is native_inspection[0]:
            _, point, label = native_inspection
            charset = voice_charset.byte_for if voice_charset else None
            before_inspection, after_inspection = (
                point.phase_commands(phase, label, room_asset.palette, "            ",
                                     charset, cue_symbols=cue_symbols)
                for phase in ("before", "after"))
        track_verbs = tracks_verb_snapshots(sequence)
        final_positions = pending_music_positions(sequence)
        track_motion = tracks_named_motion(sequence)
        track_camera = tracks_ordered_camera(sequence)
        track_variables = track_motion or (sequence.skippable and ordered_value_steps(sequence))
        terminal = sequence.steps[-1]
        transition = (f"            startRoom({terminal.room});\n" if isinstance(terminal, ChangeRoomStep) else
                      terminal.scummc("            ") if isinstance(terminal, SwitchPlayerStep) else
                      "            shutdown();\n" if isinstance(terminal, EndGameStep) else
                      "            restartGame();\n" if isinstance(terminal, RestartGameStep) else
                      f"            saveLoadThing({1 if terminal.operation == 'save' else 2},{terminal.slot});\n"
                      if isinstance(terminal, ScriptedCheckpointStep) else "")
        if isinstance(terminal, ScriptedCheckpointStep):
            checkpoint_music = checkpoint_music_by_slot.get(terminal.slot)
            if checkpoint_music is not None:
                # The request resets the flag. Both sides of a slot use the
                # same save layout, with no scheduler yield between them.
                transition += f"            saveSound({int(checkpoint_music == 'restore')});\n"
        # Balance each native counter rather than forcing it to 0 or 1:
        # another scope may already have disabled either control.
        # A player-triggered room change must not kill our script before it can thaw.
        controls = scene_channels(sequence)
        if absolute_controls:
            suspend = "".join(f"            ASSceneLease{channel} = ASControlEpoch{channel};\n"
                              f"            {name}Off();\n" for channel, name in controls)
            restore = "".join(f"            if (ASSceneLease{channel} == ASControlEpoch{channel}) {name}On();\n"
                              for channel, name in reversed(controls))
        else:
            suspend = "".join(f"            {name}Off();\n" for _, name in controls)
            restore = "".join(f"            {name}On();\n" for _, name in reversed(controls))
        if sequence.pause_background:
            suspend += "            freezeUnfreeze(1);\n"
            restore = "            freezeUnfreeze(0);\n" + restore
        if sequence.playfield_bounds is not None:
            top, bottom = sequence.playfield_bounds
            suspend += (f"            ResRoom::ASPreparePlayfield();\n"
                        f"            setScreen({top}, {bottom});\n            fadeIn(0);\n")
            restore = ("            setScreen(0, 144);\n            fadeIn(0);\n"
                       "            ResRoom::ASRedrawActiveVerbs();\n" + restore)
        elif sequence.skippable and has_fullscreen_shot(sequence):
            # An Escape during the temporary full-screen loop skips its local
            # cleanup. The existing sequence override must restore the field.
            restore = ("            setScreen(0, 144);\n"
                       "            fadeIn(0);\n"
                       "            ResRoom::ASRedrawActiveVerbs();\n" + restore)
        track_palette = tracks_live_palette(sequence)
        actions, pending = instructions_for(sequence, final_positions, track_variables, track_motion, track_palette, restore)
        if not sequence.skippable or not actions:
            return before_inspection + suspend + actions + restore + after_inspection + transition
        # ScummC's native try/override is backed by the SCUMM v6 override
        # opcodes. Escape jumps to override; every persistent effect must be
        # committed there even when the ordinary action list did not finish.
        end_states = {}
        end_object_names = {}
        end_actor_names = {}
        end_object_positions = {}
        end_object_classes = {}
        end_game_variables = {}
        end_positions = {}
        end_directions = {}
        final_stands = {}
        end_costumes = {}
        end_costume_colors = {}
        end_draw_layers = {}
        end_shadow_modes = {}
        end_verb_presentations = {}
        end_action_slots = {}
        end_talk_colors = {}
        end_talk_positions = {}
        end_clipping = {}
        end_scales = {}
        end_elevations = {}
        end_pacing = {}
        end_movement_animations = {}
        final_camera = None
        final_camera_wait = False
        inventory_steps = []
        final_shake = None
        final_transition = None
        final_fade = None
        palette_actions = []
        final_cycle_speeds = {}
        clear_fade_flag = False
        final_music = None
        final_music_level = None
        final_music_loop = None
        named_commands = {}
        legacy_stop = False
        has_named_music = any(isinstance(step, (MusicCueStep, MusicLevelStep)) and step.music_id is not None
                              for step in sequence.steps)
        final_sounds = {}
        final_sound_locks = {}
        final_room_locks = {}
        final_costume_locks = {}
        stop_native_talk = False
        restore_room_notice = False
        restore_actor_text = False
        track_music = tracks_ordered_music(sequence)
        track_branch_objects = tracks_branch_objects(sequence)
        for step in sequence.steps:
            if track_music and is_ordered_music_action(step):
                continue  # Escaped sequences that sample music replay only pending actions, in authored order.
            if track_motion and ordered_reset_setting(sequence, step):
                continue  # Already replayed in order with the full reset.
            if track_branch_objects and isinstance(step, ordered_branch_object_steps):
                continue  # A branch outcome and ordinary object mutations share the ordered commits.
            if isinstance(step, SetGameVariableStep):
                if not track_variables:
                    end_game_variables.setdefault(step.name, []).append(step)
            elif isinstance(step, ObjectClassStep):
                end_object_classes[(step.hotspot_id, step.class_id)] = step.enabled
            elif track_motion and isinstance(step, (MoveObjectStep, StampRoomObjectStep, ObjectStateStep, PickupObjectStep,
                                                     InventoryHandoffStep, CombineInventoryStep)):
                continue  # These effects must run in order before or after a named walk.
            elif isinstance(step, StampRoomObjectStep):
                if step.position is not None:
                    end_object_positions[step.hotspot_id] = step.position
                end_states[step.hotspot_id] = step.rendered_state
            elif isinstance(step, MoveObjectStep):
                end_object_positions[step.hotspot_id] = (step.x, step.y)
                # drawObjectAt always sets native image state 1. A later
                # authored state change may override it on either path.
                end_states[step.hotspot_id] = 1
            elif isinstance(step, ObjectStateStep):
                if not step.is_remote:  # Pending remote writes already run in authored order.
                    end_states[step.hotspot_id] = step.state
            elif isinstance(step, RenameActorStep):
                end_actor_names[step.actor_id] = step.name
            elif isinstance(step, RenameObjectStep):
                end_object_names[step.hotspot_id] = step.name
            elif isinstance(step, AnimateActorStep):
                # Only an explicitly authored final stand is an end pose.
                # Other animation cues remain transient and are not replayed.
                if step.animation == "stand":
                    actor = actors_by_id[step.actor_id]
                    final_stands[step.actor_id] = next(
                        item.index for item in costumes_by_name[actor.costume].animations
                        if item.name == "stand")
                else:
                    final_stands.pop(step.actor_id, None)
            elif isinstance(step, (WalkActorTargetStep, PlaceActorAtObjectStep, SavedActorPositionStep, StopActorStep)):
                final_stands.pop(step.actor_id, None)
                end_positions.pop(step.actor_id, None)
            elif isinstance(step, (MoveActorStep, WalkActorStep)):
                final_stands.pop(step.actor_id, None)
                end_positions[step.actor_id] = (step.x, step.y, room_name, True)
            elif isinstance(step, TransferActorZClipStep):
                final_stands.pop(step.actor_id, None)
                end_positions[step.actor_id] = (step.x, step.y, step.room, False)
                if not has_full_reset(sequence, step.actor_id):
                    end_clipping[step.actor_id] = (transfer_plane(step), False)
            elif isinstance(step, ActorZClipStep):
                end_clipping[step.actor_id] = (interaction_plane(step), True)
            elif isinstance(step, (ActorWalkPaceStep, ActorAnimationCadenceStep)):
                end_pacing[type(step), step.actor_id] = step
            elif isinstance(step, ActorScaleStep):
                end_scales[step.actor_id] = step
                # Both Classic box-mode operations clear force-clip themselves.
                # Only a subsequently authored clip belongs in the override.
                end_clipping.pop(step.actor_id, None)
            elif isinstance(step, ActorMovementAnimationStep):
                if not track_motion:
                    end_movement_animations[step.actor_id, step.role] = step
            elif isinstance(step, ActorCostumeStep):
                for key in tuple(end_movement_animations):
                    if key[0] == step.actor_id:
                        del end_movement_animations[key]
                end_costumes[step.actor_id] = step
                final_stands.pop(step.actor_id, None)
                for key in tuple(end_costume_colors):
                    if key[0] == step.actor_id:
                        del end_costume_colors[key]
            elif isinstance(step, ActorPaletteStep):
                end_costume_colors[step.actor_id, step.slot] = 255 if step.color is None else step.color
            elif isinstance(step, ActorShadowStep):
                end_shadow_modes[step.actor_id] = 32 if step.enabled else 0
            elif isinstance(step, ActorDrawLayerStep):
                end_draw_layers[step.actor_id] = step.layer
            elif isinstance(step, ActorElevationStep):
                end_elevations[step.actor_id] = step
            elif isinstance(step, ActorTalkColorStep):
                end_talk_colors[step.actor_id] = step.color
            elif isinstance(step, ActorTalkPositionStep):
                end_talk_positions[step.actor_id] = (step.x, step.y)
            elif isinstance(step, FaceActorStep):
                end_directions[step.actor_id] = step.direction
            elif track_camera and isinstance(step, ordered_camera):
                continue  # Keep the camera and its changing operands in order on Escape.
            elif isinstance(step, (FollowActorCameraStep, PanCameraStep, SetCameraStep)):
                final_camera = step
                final_camera_wait = False
            elif isinstance(step, WaitCameraStep):
                final_camera_wait = True
            elif isinstance(step, PickupObjectStep):
                inventory_steps.append(step)
                end_states[step.hotspot_id] = 0
            elif isinstance(step, (InventoryHandoffStep, CombineInventoryStep)):
                inventory_steps.append(step)
            elif isinstance(step, ScreenFadeStep):
                # Out(0) changes the interpreter's fade flag, not its visible image.
                # Keep the last visual target as well as a trailing explicit reset.
                clear_fade_flag = step.direction == "out" and step.effect == 0
                if not clear_fade_flag:
                    final_fade = step.direction
            elif isinstance(step, ScreenTransitionStep):
                final_transition = room_transition_argument(step.incoming, step.outgoing)
            elif isinstance(step, ScreenShakeStep):
                final_shake = step.operation
            elif isinstance(step, RoomCycleSpeed):
                final_cycle_speeds[step.name] = step
            elif isinstance(step, palette_steps) and not track_palette:
                palette_actions.append(step)
            elif isinstance(step, MusicCueStep):
                if step.music_id is not None:
                    named_commands[step.music_id] = (step.operation, None)
                    if step.music_id == room_asset.music_id:
                        # Both author controls can address the same player.
                        if final_music == "start":
                            final_music = None
                        final_music_level = final_music_loop = None
                else:
                    final_music = step.operation
                    final_music_level = None
                    final_music_loop = None
                    if step.operation == "stop":
                        legacy_stop = True
                        named_commands.clear()
                    else:
                        named_commands.pop(room_asset.music_id, None)
            elif isinstance(step, MusicLevelStep):
                if step.music_id is not None:
                    action, _ = named_commands.get(step.music_id, (None, None))
                    if action != "stop":
                        named_commands[step.music_id] = (action, step)
                        if step.music_id == room_asset.music_id:
                            final_music_level = None
                elif room_asset.music_id in named_commands:
                    action, _ = named_commands[room_asset.music_id]
                    if action != "stop":
                        named_commands[room_asset.music_id] = (action, step)
                elif final_music != "stop":
                    final_music_level = step
            elif isinstance(step, (MusicLoopStep, ClearMusicLoopStep)) and final_music != "stop":
                final_music_loop = step
            elif isinstance(step, SoundEffectStep):
                if step.operation in ("start", "stop"):
                    final_sounds[step.sound_id] = step.operation
                elif step.operation in ("lock", "unlock"):
                    final_sound_locks[step.sound_id] = step.operation
            elif isinstance(step, RoomProtectionStep):
                final_room_locks[step.room] = step.operation
            elif isinstance(step, CostumeProtectionStep):
                final_costume_locks[step.costume] = step.operation
            elif isinstance(step, ActionBarSlotStep) and not track_verbs:
                end_action_slots[step.verb] = step
            elif isinstance(step, VerbPresentationStep) and not track_verbs:
                old = end_verb_presentations.get(step.verb)
                end_verb_presentations[step.verb] = VerbPresentationStep(
                    step.verb, step.label if step.label is not None or not old else old.label,
                    step.key if step.key is not None or not old else old.key,
                    step.availability if step.availability is not None or not old else old.availability,
                    step.background_index if step.background_index is not None or not old else old.background_index)
            elif isinstance(step, RoomNoticeStep) and step.presentation == "notice":
                stop_native_talk = True
                restore_room_notice = True
            elif isinstance(step, VoiceLineStep):
                if step.thought or step.placement is not None:
                    stop_native_talk = True
                    restore_actor_text = True
                for voice in (step,*step.variants):
                    if voice.native_mouth_ticks is not None:
                        stop_native_talk = True
                    elif voice.sound_id is not None:
                        final_sounds[voice.sound_id] = "stop"
        commit = "                stopTalking();\n" if stop_native_talk else ""
        if restore_room_notice:
            commit += "                printBegin();\n"
        if restore_actor_text:
            commit += "                egoPrintBegin();\n"
        if (not any(isinstance(step, ObjectImageCursorStep) for step in sequence.steps)
                and any(isinstance(step, RestoreProjectCursorStep) for step in sequence.steps)):
            # A skipped live capture must never sample a different frame.
            # An explicitly authored return to the project pointer is stable.
            commit += "                ResRoom::ASRestoreProjectCursor();\n"
        for step in end_action_slots.values():
            commit += f"                {step.scummc()}\n"
        for settings in end_verb_presentations.values():
            commit += emit_verb_presentation(settings, "                ",
                                             voice_charset.byte_for if voice_charset else None,
                                             graphic_verbs=graphic_verbs, text_slots=text_slots,
                                             action_labels=action_labels)
        for step in inventory_steps:
            commit += inventory_action(step, "                ")
        for hotspot, (x, y) in end_object_positions.items():
            commit += move_object_code(hotspot, x, y, "                ")
        snapshot = "            ASMusicPositionDone = 0;\n" if final_positions else ""
        if track_variables or track_palette:
            # Escape finishes pending mutations in authored order. Re-issuing
            # a completed walk would resample its target; rerolling is similar.
            snapshot += "            ASCommittedSteps = 0;\n"
            if tracks_awaited_results(sequence):
                snapshot += "            ASAwaitCaptured = 0;\n            ASAwaitProgress = 0;\n"
            if tracks_timed_branches(sequence):
                snapshot += f"            {BRANCH_PROGRESS} = 0;\n"
            next_palette = {}
            successor = None
            if track_palette:
                for number in range(len(pending), 0, -1):
                    _, step = pending[number - 1]
                    if isinstance(step, RoomPaletteTransition):
                        # Settle a blend that started but has not yet been
                        # observed or changed by a subsequent palette action.
                        next_palette[number] = successor
                    if isinstance(step, palette_steps):
                        successor = number
            for number, (action, _) in enumerate(pending, start=1):
                limit = next_palette.get(number, number)
                if limit is None:
                    commit += "".join("    " + line for line in action.splitlines(True))
                else:
                    commit += (f"                if (ASCommittedSteps < {limit}) {{\n"
                               + "".join("        " + line for line in action.splitlines(True))
                               + "                }\n")
        for name, operations in end_game_variables.items():
            symbol = game_value_expression(name)
            last_set = max((i for i, step in enumerate(operations) if not step.relative), default=-1)
            if last_set >= 0:
                commit += f"                {symbol} = {operations[last_set].value};\n"
            else:
                local = game_value_snapshot(name)
                snapshot += f"            {local} = {symbol};\n"
                commit += f"                {symbol} = {local};\n"
            for step in operations[last_set+1:]:
                commit += f"                {symbol} = {symbol} + ({step.value});\n"
        for (hotspot, class_id), enabled in end_object_classes.items():
            value = class_id | (128 if enabled else 0)
            commit += f"                setObjectClass({hotspot},[{value}]);\n"
        for hotspot, state in end_states.items():
            commit += object_state_code(room_asset, hotspot, state, "                ")
        for actor, name in end_actor_names.items():
            commit += rename_actor_code(actor, name, "                ")
        for hotspot, name in end_object_names.items():
            commit += f"                {rename_object_code(hotspot, name)}\n"
        for actor, (x, y, destination, require_presence) in (() if track_motion else end_positions.items()):
            if require_presence:
                commit += f"                if (getActorRoom({actor}) == VAR_ROOM) {{\n"
            commit += f"                putActorAt({actor}, {x}, {y}, {destination});\n"
            if require_presence:
                commit += "                }\n"
        # SO_ACTOR_FACE sets MF_TURN even after an actor is put down.
        # SO_STEP_DIST recalculates the old waypoint whenever _moving is
        # nonzero. Restore walking pace after positioning but before facing,
        # or Escape can restart the path that it was supposed to cancel.
        for step in end_pacing.values():
            if not track_motion and isinstance(step, ActorWalkPaceStep):
                destination = end_positions.get(step.actor_id)
                target = destination[2] if destination is not None and destination[2] != room_name else "VAR_ROOM"
                commit += actor_setting_code(step, "                ", target)
        for actor, direction in (() if track_motion else end_directions.items()):
            native_direction = actor_facing_angle(direction)
            # A later explicit transfer is committed before the facing state.
            # In that case preserve the earlier facing on the moved Actor.
            destination = end_positions.get(actor)
            if destination is not None and destination[2] != room_name:
                commit += f"                if (getActorRoom({actor}) == {destination[2]}) {{\n"
            else:
                commit += f"                if (getActorRoom({actor}) == VAR_ROOM) {{\n"
            commit += (f"                    setCurrentActor({actor});\n"
                       f"                    setActorDirection({native_direction});\n"
                       "                    setCurrentActor(VAR_EGO);\n"
                       "                }\n")
        for step in (() if track_motion else end_costumes.values()):
            commit += costume_change(step, "                ")
        for step in end_movement_animations.values():
            destination = end_positions.get(step.actor_id)
            target = destination[2] if destination is not None and destination[2] != room_name else "VAR_ROOM"
            commit += movement_animation_code(step, "                ", target)
        for actor, index in final_stands.items():
            commit += (f"                if (getActorRoom({actor}) == VAR_ROOM) {{\n"
                       f"                    animateActor({actor},{index});\n"
                       "                }\n")
        for (actor, slot), color in end_costume_colors.items():
            destination = end_positions.get(actor)
            target = destination[2] if destination is not None and destination[2] != room_name else "VAR_ROOM"
            commit += (f"                if (getActorRoom({actor}) == {target}) {{\n"
                       f"                    setCurrentActor({actor});\n"
                       f"                    setActorPalette({slot},{color});\n"
                       "                    setCurrentActor(VAR_EGO);\n"
                       "                }\n")
        for values, command in ((end_draw_layers, lambda layer: f"setActorLayer({layer});"),
                                (end_shadow_modes, lambda mode: f"setActorShadowMode({mode});"),
                                (end_talk_colors, lambda color: f"setActorTalkColor({color});"),
                                (end_talk_positions, lambda pos: f"setActorTalkPos({pos[0]},{pos[1]});")):
            for actor, value in values.items():
                destination = end_positions.get(actor)
                target = destination[2] if destination is not None and destination[2] != room_name else "VAR_ROOM"
                commit += (f"                if (getActorRoom({actor}) == {target}) {{\n"
                           f"                    setCurrentActor({actor});\n"
                           f"                    {command(value)}\n"
                           "                    setCurrentActor(VAR_EGO);\n"
                           "                }\n")
        for step in (*(() if track_motion else end_scales.values()), *end_elevations.values(),
                     *(step for step in end_pacing.values()
                                              if isinstance(step, ActorAnimationCadenceStep))):
            actor = step.actor_id
            destination = end_positions.get(actor)
            target = destination[2] if destination is not None and destination[2] != room_name else "VAR_ROOM"
            commit += actor_setting_code(step, "                ", target)
        clipping_commit = ""
        for actor, (plane, require_presence) in end_clipping.items():
            if require_presence:
                clipping_commit += f"                if (getActorRoom({actor}) == VAR_ROOM) {{\n"
            clipping_commit += (f"                setCurrentActor({actor});\n"
                       f"                setActorZClip({plane});\n"
                       f"                setActorElevation(getActorElevation({actor}) + 1);\n"
                       f"                setActorElevation(getActorElevation({actor}) - 1);\n"
                       "                setCurrentActor(VAR_EGO);\n")
            if require_presence:
                clipping_commit += "                }\n"
        commit += clipping_commit
        if isinstance(final_camera, PanCameraStep):
            commit += f"                panCameraTo({final_camera.x});\n"
            commit += "                waitForCamera();\n"
        elif isinstance(final_camera, SetCameraStep):
            commit += f"                setCameraAt({final_camera.x});\n"
        elif isinstance(final_camera, FollowActorCameraStep):
            actor = final_camera.actor_symbol
            commit += (f"                if (getActorRoom({actor}) == VAR_ROOM) {{\n"
                       f"                    cameraFollowActor({actor});\n"
                       + ("                    waitForCamera();\n" if final_camera_wait else "")
                       + "                }\n")
        # Keep ordered writes on Escape. The native interpolator has only
        # one buffer, so a skipped blend gets one display tick to finish.
        for action in palette_actions:
            commands = (action.settle_commands(room_asset.palette_sets)
                        if isinstance(action, RoomPaletteTransition) else (palette_command(action),))
            commit += "".join(f"                {command}\n" for command in commands)
        for cycle_speed in final_cycle_speeds.values():
            commit += f"                {cycle_speed_scummc(cycle_speed, room_asset.palette_cycles)}\n"
        if final_fade == "out":
            commit += "                fadeOut(129);\n"
        elif final_fade == "in":
            commit += "                fadeIn(0);\n"
        if clear_fade_flag:
            commit += "                fadeOut(0);\n"
        if final_transition is not None:
            commit += f"                screenEffect({final_transition});\n"
        if final_shake is not None:
            commit += ("                setShakeOn();\n" if final_shake == "start"
                       else "                setShakeOff();\n")
        if legacy_stop and has_named_music and final_music != "stop":
            # The existing default stop clears every player. Start only the
            # tracks authored after that stop when settling a mixed sequence.
            commit += "                stopMusic();\n"
        if final_music == "start" and (final_music_level is not None or final_music_loop is not None
                                       or final_positions):
            # A skipped start can still be necessary. Never restart a
            # track already playing when settling an authored music cue.
            commit += (f"                if (!isSoundRunning({room_asset.music_id})) {{\n"
                       f"                    startMusic({room_asset.music_id});\n"
                       "                }\n")
        elif final_music is not None:
            commit += (f"                startMusic({room_asset.music_id});\n"
                       if final_music == "start" else "                stopMusic();\n")
        if final_music_level is not None:
            commit += f"                imPlayerFade({room_asset.music_id}, {final_music_level.native_volume}, 0);\n"
        if final_music_loop is not None:
            commit += f"                {native_music_loop(final_music_loop)}\n"
        for music_id, (operation, level) in named_commands.items():
            target = music_symbol(music_id)
            if operation == "stop":
                commit += f"                imStopSound({target});\n"
            elif operation == "start":
                # Settle the selected song without restarting an active player.
                commit += f"                if (!isSoundRunning({target})) {{ {start_named_track(target)} }}\n"
            if level is not None:
                command = (f"imPlayerFade({target}, {level.native_volume}, 0);" if level.music_id is None else
                           named_level(level, instant=True))
                commit += f"                {command}\n"
        for index, ordinal in final_positions.items():
            pending_position = "!ASMusicPositionDone" if ordinal == 1 else f"ASMusicPositionDone < {ordinal}"
            commit += (f"                if ({pending_position}) {{\n"
                       f"                    {native_music_position(sequence.steps[index])}\n"
                       "                }\n")
        for sound_id, operation in final_sounds.items():
            commit += f"                {operation}Sound({sound_id});\n"
        for sound_id, operation in final_sound_locks.items():
            commit += f"                {operation}Sound({sound_id});\n"
        for target_room, operation in final_room_locks.items():
            commit += f"                {operation}Room({target_room});\n"
        for costume, operation in final_costume_locks.items():
            commit += f"                {operation}Costume(ResRoom::{costume}Cost);\n"
        scene_type = _AUTHORED_SCENE_CONTROLS if controls else 0
        # A plain try still handles Escape. ScummC rejects empty statement blocks.
        override = (" override {\n"
                    + "                    if(VAR_OVERRIDE) {\n"
                    + "".join("        " + line for line in commit.splitlines(True))
                    + "                    }\n"
                    + "                }") if commit else ""
        return (before_inspection + suspend + snapshot + f"            cutscene({scene_type}) {{\n"
                + "                try {\n"
                + "".join("        " + line for line in actions.splitlines(True))
                + f"                }}{override}\n"
                + "            }\n"
                + restore + after_inspection + transition)

    def condition_expression(sequence):
        if sequence.condition_variable is not None:
            return game_value_expression(sequence.condition_variable)
        if sequence.condition_hotspot_id is not None:
            return f"getObjectState({sequence.condition_hotspot_id})"
        return None

    from .scumm_condition_groups import fold_condition_rows

    def full_condition(sequence):
        if sequence.condition_native is not None:
            expression = native_predicate_source(sequence.condition_native, (item.id for item in room_sounds),
                                                 actor_ids=(actor.id for actor in actors),
                                                 walkbox_count=len(room_asset.walkboxes) if room_asset else 0,
                                                 inventory_rooms=inventory_rooms, room_name=room_name,
                                                 costume_ids=costumes_by_name, cue_symbols=cue_symbols)
        else:
            first = condition_expression(sequence)
            if first is None:
                return None
            expression = (compare_game_value(sequence.condition_variable, sequence.condition_operator,
                                             sequence.condition_state)
                          if sequence.condition_variable is not None
                          else f"{first} {sequence.condition_operator} {sequence.condition_state}")
        def combine(join, left, right):
            token = "&&" if join == "and" else "||"
            return f"({left}) {token} ({right})"

        rows = [(join, compare_game_value(target[4:], operator, value) if target.startswith("var:")
                 else f"getObjectState({target}) {operator} {value}")
                for join, target, operator, value in sequence.condition_tail]
        return fold_condition_rows(expression, rows, sequence.condition_groups, combine)

    for group in grouped.values():
        sequence = group[0]
        marker = f"    object {sequence.hotspot_id} {{\n"
        if source.count(marker) != 1:
            raise ValueError(f"Missing native interaction hotspot: {sequence.hotspot_id}")
        start = source.index(marker) + len(marker)
        end = source.find("    object ", start)
        if end == -1:
            end = source.find("    local script entry()", start)
        if end == -1:
            raise ValueError(f"Cannot isolate native interaction hotspot: {sequence.hotspot_id}")
        segment = source[start:end]
        verb_marker = "        verb(int vrb, int objA, int objB) {\n"
        case_marker = f"        case {sequence.verb}:\n"
        extend_talk = sequence.verb == "TalkTo" and segment.count(case_marker) == 1
        extend_use = sequence.verb == "Use" and segment.count(case_marker) == 1
        extend_walk = sequence.verb == "WalkTo" and segment.count(case_marker) == 1
        extend_look = sequence.verb == "LookAt" and segment.count(case_marker) == 1
        if segment.count(verb_marker) != 1 or (case_marker in segment and not (extend_talk or extend_use or extend_walk or extend_look)):
            raise ValueError(f"Conflicting native interaction verb on {sequence.hotspot_id}")
        if sequence.verb == "TalkTo" and (not extend_talk or any(
                not item.has_condition for item in group)):
            raise ValueError("TalkTo alternative requires existing dialogue and explicit condition")
        fallback_code = ""
        if all(item.has_condition for item in group) and any(item.fallback_when_unmatched for item in group):
            fallback_actor = next((actor.id for actor in actors if actor.room == room_name
                                   and actor.talk_hotspot == sequence.hotspot_id), "0")
            fallback_code = f"ResRoom::ASGuardFallback(vrb, objA, objB, {fallback_actor}); "
        if sequence.verb == "WalkTo":
            target = next((h for h in room_asset.hotspots if h.id == sequence.hotspot_id), None) if room_asset else None
            if (not extend_walk or target is None or target.exit_destination is None
                    or target.open_sprite_pixels is not None
                    or any(full_condition(item) is None for item in group)
                    or any(isinstance(step, (ChangeRoomStep, SwitchPlayerStep, EndGameStep, RestartGameStep, ScriptedCheckpointStep))
                           for item in group for step in item.steps)):
                raise ValueError("WalkTo sequence requires an explicitly guarded free exit")

            # A denied passage can tell the player why it is blocked. Every
            # denial must still return before the original traversal below.
            denied = "{ " + fallback_code + "return; }" if fallback_code else "return;"

            def walk_actions(item):
                ownership = "".join(f"            if(getObjectOwner({ref}) != VAR_EGO) {denied}\n"
                                    for ref in item.requires_inventory)
                return ownership + playable_sequence(item)

            if len(group) == 1:
                native = f"            if(!({full_condition(sequence)})) {denied}\n" + walk_actions(sequence)
            else:
                native = ""
                for index, variant in enumerate(group):
                    conditional = "else if" if index else "if"
                    native += (f"            {conditional}({full_condition(variant)}) {{\n"
                               + "".join("    " + line for line in walk_actions(variant).splitlines(True))
                               + "            }\n")
                # Only a matched variant can reach the original traversal below.
                native += "            else { " + fallback_code + "return; }\n"
        elif sequence.verb == "Use":
            if not extend_use or room_asset is None:
                raise ValueError("Use sequence requires an existing guarded Use branch")
            native = ""  # Insert each sequence into its own operand branch below.
        elif extend_talk or extend_look:
            # When a conditional TalkTo replaces the normal response, close
            # any earlier topic menu. A LookAt only replaces the description.
            existing = (next((rule for rule in room_asset.talk_rules
                              if rule.speaker_id == sequence.hotspot_id), None)
                        if extend_talk and room_asset else None)
            close_topics = ("".join(object_state_code(room_asset, choice.object_id, 0, "                ")
                                    for stage in (existing, *existing.stages) for choice in stage.choices)
                            if existing else "")
            native = ""
            for branch in (item for item in group if item.has_condition):
                native += (f"            if({full_condition(branch)}) {{\n"
                           + close_topics
                           + "".join("    " + line for line in playable_sequence(branch).splitlines(True))
                           + "                return;\n            }\n")
            unconditional = next((item for item in group if not item.has_condition), None)
            if unconditional is not None:
                native += playable_sequence(unconditional) + "            return;\n"
        elif len(group) == 1:
            expression = condition_expression(sequence)
            inverse = {"==": "!=", "!=": "==", "<": ">=", "<=": ">", ">": "<=", ">=": "<"}
            if (sequence.condition_native is not None or sequence.condition_second_target is not None
                    or isinstance(sequence.condition_state, (str, tuple))
                    or valid_list_index(sequence.condition_variable) is not None):
                missed = "{ " + fallback_code + "return; }" if fallback_code else "return;"
                guard = f"            if(!({full_condition(sequence)})) {missed}\n"
            else:
                missed = "{ " + fallback_code + "return; }" if fallback_code else "return;"
                guard = (f"            if({expression} {inverse[sequence.condition_operator]} {sequence.condition_state}) {missed}\n"
                         if expression is not None else "")
            native = (f"        case {sequence.verb}:\n" + guard
                      + playable_sequence(sequence) + "            return;\n")
        else:
            native = f"        case {sequence.verb}:\n"
            for branch in (item for item in group if item.has_condition):
                native += (f"            if({full_condition(branch)}) {{\n"
                           + "".join("    " + line for line in playable_sequence(branch).splitlines(True))
                           + "                return;\n            }\n")
            fallback = next((item for item in group if not item.has_condition), None)
            if fallback is not None:
                native += playable_sequence(fallback)
            elif fallback_code:
                native += f"            {fallback_code.rstrip()}\n"
            native += "            return;\n"
        # ScummC declares verb-local variables before the case labels.
        # Insert the snapshots once per object, even with several verbs.
        local_names = sorted({name for item in active if item.hotspot_id == sequence.hotspot_id
                              and item.skippable and not ordered_value_steps(item) and not tracks_named_motion(item)
                              for name in relative_value_snapshot_names(item.steps)})
        declarations = "".join(f"            int {game_value_snapshot(name)};\n" for name in local_names
                               if f"int {game_value_snapshot(name)};" not in segment)
        if (any(item.hotspot_id == sequence.hotspot_id and pending_music_positions(item)
                for item in active) and "int ASMusicPositionDone;" not in segment):
            declarations += "            int ASMusicPositionDone;\n"
        if (any(item.hotspot_id == sequence.hotspot_id and any(
                isinstance(step, MusicPositionStep) and step.operation == "wait" for step in item.steps)
                for item in active) and "int ASMusicWaitBeat;" not in segment):
            declarations += ("            int ASMusicWaitBeat;\n"
                             "            int ASMusicPreviousBeat;\n"
                             "            int ASMusicPreviousTick;\n")
        if (any(item.hotspot_id == sequence.hotspot_id and any(
                isinstance(step, (WaitAnimationMarkerStep, WaitRoomObjectStep, ScreenOverlayStep))
                or (isinstance(step, RoomCueStep) and step.operation == "wait")
                for step in item.steps)
                for item in active) and "int ASAnimationWaitLeft;" not in segment):
            declarations += "            int ASAnimationWaitLeft;\n"
        if (any(item.hotspot_id == sequence.hotspot_id and item.skippable
                and (ordered_value_steps(item) or tracks_named_motion(item) or tracks_live_palette(item)) for item in active)
                and "int ASCommittedSteps;" not in segment):
            declarations += "            int ASCommittedSteps;\n"
        branch_declaration = f"            int {BRANCH_PROGRESS};"
        if (any(item.hotspot_id == sequence.hotspot_id and tracks_timed_branches(item) for item in active)
                and branch_declaration not in segment):
            declarations += branch_declaration + "\n"
        if absolute_controls:
            channels = {channel for item in active if item.hotspot_id == sequence.hotspot_id
                        for channel, _ in scene_channels(item)}
            for channel in sorted(channels):
                declaration = f"            int ASSceneLease{channel};\n"
                if declaration not in segment:
                    declarations += declaration
        if (any(item.hotspot_id == sequence.hotspot_id and tracks_awaited_results(item) for item in active)
                and "int ASAwaitCaptured;" not in segment):
            declarations += "            int ASAwaitCaptured;\n            int ASAwaitProgress;\n"
        from .scumm_cue_local_layout import awaited_symbol
        slots = max((awaited_slot_count(item.steps, cues) for item in active
                     if item.hotspot_id == sequence.hotspot_id), default=0)
        declarations += "".join(f"            int {awaited_symbol(index)};\n" for index in range(slots)
                                if f"int {awaited_symbol(index)};" not in segment)
        if declarations:
            segment = segment.replace(verb_marker, verb_marker + declarations, 1)
        # Keep declarations ahead of every case, including later groups.
        insertion = segment.index(verb_marker) + len(verb_marker)
        while segment.startswith(("            int ASBefore_", "            int ASBeforeList_", "            int ASBeforeGrid_",
                                  "            int ASUseVariant;",
                                  "            int ASMusicPositionDone;", "            int ASMusicWaitBeat;",
                                  "            int ASMusicPrevious", "            int ASAnimationWaitLeft;",
                                  "            int ASCommittedSteps;", branch_declaration, "            int ASSceneLease",
                                  "            int ASAwaitLocal", "            int ASAwaitCaptured;", "            int ASAwaitProgress;"), insertion):
            insertion = segment.index("\n", insertion) + 1
        if extend_talk or extend_walk or extend_look:
            insertion = segment.index(case_marker) + len(case_marker)
            if extend_walk and target.return_of is not None:
                from .scumm_assets import return_guard_source
                guard = return_guard_source(target)
                if not segment.startswith(guard, insertion):
                    raise ValueError("Unexpected generated return guard")
                insertion += len(guard)
        elif extend_use:
            from .scumm_assets import use_rule_guard
            case_start = segment.index(case_marker) + len(case_marker)
            by_source = {}
            for variant in group:
                rule = resolve_sequence_use_rule(room_asset.use_rules, variant)
                by_source.setdefault(rule.item_id, (rule, []))[1].append(variant)
            for rule, variants in by_source.values():
                branch = variants[0]
                if rule.destination_room is not None:
                    raise ValueError("Use sequence cannot replace a native room transition")
                guard = f"            if({use_rule_guard(rule)}) {{\n"
                branch_start = segment.find(guard, case_start)
                if branch_start < 0:
                    raise ValueError("Missing native Use operand guard")
                body = branch_start + len(guard)
                condition = full_condition(branch)
                if len(variants) == 1 and condition is not None:
                    # Preserve the old single-rule source shape. Qualified guards
                    # must not suppress effects of a different inventory operand.
                    position = case_start if branch.use_item_id is None else body
                    indent = "            " if branch.use_item_id is None else "                "
                    prefix = f"{indent}if(!({condition})) return;\n"
                    segment = segment[:position] + prefix + segment[position:]
                    body += len(prefix)
                success_return = "                return;\n            }\n"
                success = segment.find(success_return, body)
                if success < 0:
                    raise ValueError("Missing native Use success return")
                if len(variants) == 1:
                    actions = ("                waitForMessage();\n"
                               + "".join("    " + line for line in playable_sequence(branch).splitlines(True)))
                    segment = segment[:success] + actions + segment[success:]
                    continue
                # Snapshot the selected alternative before the original effects.
                # A guard can read state that the Use rule itself changes.
                choices = [full_condition(item) for item in variants]
                fallback = next((i for i, cond in enumerate(choices, 1) if cond is None), 0)
                select = f"                ASUseVariant = {fallback};\n"
                for i, cond in enumerate(choices, 1):
                    if cond is not None:
                        select += f"                if({cond}) ASUseVariant = {i};\n"
                if not fallback:
                    select += "                if(ASUseVariant == 0) return;\n"
                actions = "                waitForMessage();\n"
                for i, item in enumerate(variants, 1):
                    actions += (f"                if(ASUseVariant == {i}) {{\n"
                                + "".join("        " + line for line in playable_sequence(item).splitlines(True))
                                + "                    return;\n                }\n")
                segment = segment[:body] + select + segment[body:success] + actions + segment[success:]
            if any(len(variants) > 1 for _, variants in by_source.values()):
                segment = segment.replace(verb_marker, verb_marker + "            int ASUseVariant;\n", 1)
            source = source[:start] + segment + source[end:]
            continue
        segment = segment[:insertion] + native + segment[insertion:]
        source = source[:start] + segment + source[end:]
    if definitions:
        entry_marker = "    local script entry() {\n"
        arrivals = "".join(start_cue(cue_id, "        ") for cue_id, cue in definitions.items()
                           if cue.start_on_entry)
        arrivals += "".join(f"        {symbol}();\n" for symbol in zone_symbols.values())
        if arrivals:
            if source.count(entry_marker) != 1:
                raise ValueError(f"Missing native entry for background cues in {room_name}")
            # Native room placement, walkboxes, camera and cursor setup stay
            # first. The scheduled local cue owns its waits, not ENCD.
            end = source.index("\n    }\n", source.index(entry_marker)) + 1
            source = source[:end] + arrivals + source[end:]
        exit_marker = "    local script exit() {\n"
        cleanup = "".join(cancel_cue(cue_id, "        ") for cue_id, cue in definitions.items()
                          if cue.scope == "room")
        departures = "".join(start_cue(cue_id, "        ") for cue_id, cue in definitions.items()
                             if cue.start_on_exit)
        unwatch = "".join(f"        if (isScriptRunning({symbol})) stopScript({symbol});\n"
                          for symbol in zone_symbols.values())
        exit_actions = unwatch + cleanup + departures
        if not exit_actions:
            return source
        if exit_marker in source:
            source = source.replace(exit_marker, exit_marker + exit_actions, 1)
        else:
            if source.count(entry_marker) != 1:
                raise ValueError(f"Missing native entry for background cues in {room_name}")
            source = source.replace(entry_marker, exit_marker + exit_actions + "    }\n" + entry_marker, 1)
    return source


def read_icon_ids(argument: str) -> tuple[str, ...]:
    if argument.startswith("@"):
        argument = Path(argument[1:]).read_text(encoding="ascii").strip()
    ids = tuple(argument.split(",")) if argument else ()
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", icon) for icon in ids):
        raise ValueError("Invalid or duplicated inventory icon IDs")
    return ids


def main() -> int:
    if len(sys.argv) not in (4, 6):
        print("Usage: python -m adventure_studio.scumm_bootstrap INPUT OUTPUT ROOM_NAME [HEADER_INPUT ICON_IDS]")
        return 2
    original = Path(sys.argv[1]).read_text(encoding="utf-8")
    result = retarget_upstream_bootstrap(original, sys.argv[3])
    if len(sys.argv) == 6:
        icon_ids = read_icon_ids(sys.argv[5])
        result = inject_inventory_objects(result, icon_ids)
        header = Path(sys.argv[4]).read_text(encoding="utf-8")
        patched_header = inject_inventory_declarations(header, icon_ids)
        Path(sys.argv[2]).with_name("common.sch").write_text(patched_header, encoding="utf-8")
    Path(sys.argv[2]).write_text(result, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

