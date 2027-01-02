"""Normal room interaction controls for a named background action list."""

from math import isfinite

from .scumm_cue_handoff import cue_handoff_targets
from .scumm_zone_trigger import WalkZoneTrigger
from .scumm_cue_cases import CASES_CUE_KIND, CueCases
from .scumm_cue_repeat import CUE_REPEAT_ACTIONS
from .scumm_verb_presentation import FALLBACK_GAME_VERBS
from .scumm_game_state_sample import game_state_source_choices
from .scumm_cue_condition import BRANCH_CUE_KIND, COMPARISONS, CONTINUE_CUE_KIND, LOCAL_CUE_VALUE_PREFIX, OPERATORS, BranchCue, cue_operand_description
from .scumm_queued_game_actions import AUTHORED_PLAYER_COMMAND_KIND, AUTHORED_PLAYER_VERBS, QUEUED_GAME_ACTIONS
from .scumm_frame_wait import DIALOGUE_STOP_KIND, DIALOGUE_WAIT_KIND, FRAME_WAIT_KIND
from .scumm_room_notice import ROOM_NOTICE_KIND
from .scumm_cue_local_layout import CUE_TEMPORARY_LABELS
from .scumm_project import PUZZLE_FLAG_ACTIONS, puzzle_flag_form_choices, puzzle_flag_label, puzzle_flag_names
from .scumm_project import GAMEPLAY_CONTROL_LABELS, RoomCue, game_variable_names, parse_document, room_cue_temporaries
from .scumm_state_lists import state_value_choices
from .scumm_state_grid import grid_value_choices
from .scumm_value_calculation import CALCULATE_GAME_VALUE_KIND, CALCULATION_OPERATORS
from .studio_sequences import (
    CAPTURE_CUE_VALUE_KIND, COPY_GAME_VALUE_KIND, ROOM_BRIGHTNESS_KIND, ROOM_COLOR_KIND, ROOM_TINT_KIND, ROOM_PALETTE_ACTION_KINDS, ROOM_PALETTE_TRANSFER_LABELS,
    CUE_ACTOR_ACTIONS, WAIT_ACTOR_REDRAW_KIND, SOUND_EFFECT_KINDS, _describe, _step_fields,
    ROOM_CUE_START, ROOM_CUE_STOP, ROOM_CUE_WAIT, edit_room_cue_action, remove_room_cue, room_action_sound_ids, save_room_cue, set_room_cue_result,
)


ROOT_BRANCH = "main"
CONDITION_ACTIONS = (CONTINUE_CUE_KIND, BRANCH_CUE_KIND)
DECISION_ACTIONS = (*CONDITION_ACTIONS, CASES_CUE_KIND)
CUE_CONTROL_ACTIONS = (ROOM_CUE_START, ROOM_CUE_STOP, ROOM_CUE_WAIT)


def _flag_condition_choice(value):
    return isinstance(value, str) and value.startswith("mark:")


def cue_decision_choices(document, room_name, cue_id):
    if document is None:
        return []
    choices = [(name, "var:" + name) for name in game_variable_names(document)]
    choices.extend(game_state_source_choices(document, room_name))
    return choices + cue_temporary_choices(document, room_name, cue_id)


def cue_temporary_choices(document, room_name, cue_id):
    current = next((cue for cue in document.room_cues
                    if (cue.room, cue.id) == (room_name, cue_id)), None) if document else None
    return ([(f"Temporär: {name}", LOCAL_CUE_VALUE_PREFIX + name)
             for name in room_cue_temporaries(current)] if current is not None else [])


def _branch_lists(actions):
    lists = {ROOT_BRANCH: ("Hauptablauf", (), actions)}

    def find(children, path=(), location=""):
        for i, action in enumerate(children):
            if isinstance(action, BranchCue):
                arms = (("when_true", "Dann", action.when_true), ("when_false", "Sonst", action.when_false))
                condition = action.describe()
            elif isinstance(action, CueCases):
                arms = action.arm_lists()
                condition = cue_operand_description(action.name)
            else:
                continue
            for arm, name, steps in arms:
                address = (*path, (i, arm))
                token = "/".join(f"{index}:{side}" for index, side in address)
                label = f"{location}{i+1} · {name}: {condition}"
                lists[token] = (label, address, steps)
                find(steps, address, label + " / ")

    find(actions)
    return lists


def _branch_at(raw, room, cue_id, section):
    cue = next((item for item in parse_document(raw).room_cues
                if (item.room, item.id) == (room, cue_id)), None) if raw else None
    return _branch_lists(getattr(cue, section, ()) if cue else ())


def build_room_cue_controls(gr):
    common_triggers = (("Durch eine Interaktion", "manual"), ("Beim Betreten", "entry"))
    zone_modes = ("zone-enter", "zone-leave")
    local_triggers = (*common_triggers, ("Beim Verlassen (sofort im Raum)", "exit"),
                      ("Wenn eine Figur eine Laufzone betritt", zone_modes[0]),
                      ("Wenn eine Figur eine Laufzone verlässt", zone_modes[1]))

    def zone_choices(document, room_name):
        area = next((r for r in document.rooms if r.name == room_name), None) if document else None
        boxes = [(item.name_bytes.split(b"\0", 1)[0].decode("utf-8", errors="replace") or f"Laufzone {index}", index)
                 for index, item in enumerate(area.walkboxes, 1)] if area is not None else []
        actors = [("Aktuelle Spielfigur", "player"),
                  *((actor.display_name or actor.id, actor.id) for actor in (document.actors if document else ()))]
        return boxes, actors

    game_triggers = (*common_triggers, ("Beim Verlassen", "exit"), ("Beim Spielstart", "game-start"),
                     ("Bei einer Inventaraktion", "inventory-update"),
                     ("Vor Speichern oder Laden", "save-load-before"),
                     ("Nach Speichern oder Laden", "save-load-after"),
                     ("Wenn eine Spielaktion keine eigene Reaktion hat", "unhandled-action"),
                     ("Beim Beginn einer Zwischenszene", "scene-start"),
                     ("Am Ende einer Zwischenszene", "scene-end"))

    def trigger_choices(mode):
        return game_triggers if mode == "game" else local_triggers

    any_feedback_verb = "-"
    def feedback_choices(document):
        return [("Alle unbelegten Verben", any_feedback_verb),
                *((label, verb) for verb, label in FALLBACK_GAME_VERBS.items()),
                *((verb.label, verb.id) for verb in (document.custom_verbs if document else ()))]

    any_inventory_item = "-"

    def inventory_choices(document, room_name):
        return [("Jeder Gegenstand", any_inventory_item),
                *((f"{item.label} ({room.name})", item.id if room.name == room_name else f"{room.name}::{item.id}")
                  for room in (document.rooms if document else ()) for item in room.hotspots if item.pickup)]

    no_handoff = "-"
    finish = ("Ablauf endet hier", no_handoff)

    def handoff_choices(document, room_name, mode):
        reference = RoomCue(room_name, "", "", (), scope=mode)
        targets = cue_handoff_targets(reference, document.room_cues) if document else ()
        return [finish, *((item.label + (" (spielweit)" if item.scope == "game" else ""), item.id)
                          for item in targets)]

    variable_kinds = ("Spielvariable setzen", "Spielvariable ändern", "Spielvariable zufällig setzen",
                      COPY_GAME_VALUE_KIND, CAPTURE_CUE_VALUE_KIND, CALCULATE_GAME_VALUE_KIND)
    queue_kinds = tuple(label for label, _ in QUEUED_GAME_ACTIONS.values())
    kinds = (*SOUND_EFFECT_KINDS, "Objektzustand setzen", "Warten", FRAME_WAIT_KIND, DIALOGUE_WAIT_KIND, DIALOGUE_STOP_KIND, ROOM_NOTICE_KIND,
             *ROOM_PALETTE_ACTION_KINDS, *variable_kinds, *PUZZLE_FLAG_ACTIONS, *CUE_TEMPORARY_LABELS, *DECISION_ACTIONS, *GAMEPLAY_CONTROL_LABELS.values(),
             AUTHORED_PLAYER_COMMAND_KIND, *CUE_ACTOR_ACTIONS, *queue_kinds, *CUE_CONTROL_ACTIONS)
    with gr.Group(elem_id="room-cue-editor"):
        gr.Markdown("### Hintergrundabläufe\nDiese Schritte laufen unabhängig von einer Interaktion. "
                    "Ein Raum kann beim Verlassen noch sofort seine Objekte oder Spielwerte ändern. "
                    "Soll ein Ablauf nach dem Wechsel weiterlaufen oder beim Spielstart beginnen, wähle „Spielweit“. "
                    "Eine gesperrte Spieleingabe über einen automatischen Ablauf wieder freigeben.")
        with gr.Row():
            cue = gr.Dropdown(label="Hintergrundablauf", elem_id="room-cue-select")
            label = gr.Textbox(label="Name des Hintergrundablaufs", elem_id="room-cue-name")
            clear = gr.Button("Neuer Ablauf")
            save = gr.Button("Ablauf speichern", elem_id="room-cue-save")
            delete = gr.Button("Ablauf löschen")
        scope = gr.Radio([("Nur in diesem Raum", "room"), ("Spielweit", "game")],
                         value="room", label="Geltungsbereich", interactive=True, elem_id="room-cue-scope")
        trigger = gr.Radio(trigger_choices("room"),
                           value="manual", label="Starten", interactive=True, elem_id="room-cue-trigger")
        zone_box = gr.Dropdown(label="Laufzone", visible=False, elem_id="room-cue-zone")
        zone_actor = gr.Dropdown(label="Figur für den Zonenwechsel", choices=zone_choices(None, None)[1],
                                value="player", visible=False, elem_id="room-cue-zone-actor")
        feedback_verb = gr.Dropdown(choices=feedback_choices(None), value=any_feedback_verb,
                                    label="Rückmeldung für Spielverb", visible=False,
                                    elem_id="room-cue-feedback-verb",
                                    info="Eine passende Antwort für ein bestimmtes Verb hat Vorrang.")
        inventory_item = gr.Dropdown(choices=inventory_choices(None, None), value=any_inventory_item,
                                     label="Inventaraktion für Gegenstand", visible=False,
                                     elem_id="room-cue-inventory-item")
        continues = gr.Checkbox(label="Während einer Szenenpause weiterlaufen",
                                 info="Für Abläufe, die eine Einspielung ausdrücklich nicht anhalten soll.",
                                 elem_id="room-cue-continues-during-scene")
        overlaps = gr.Checkbox(label="Jede Auslösung separat ausführen",
                               info="Ein weiterer Aufruf startet auch dann, wenn einer schon läuft. "
                                    "Beim Stoppen enden alle Aufrufe dieses Ablaufs.",
                               elem_id="room-cue-parallel-starts")
        repeat_until_stopped = gr.Checkbox(
            label="Ohne feste Durchlaufzahl wiederholen", value=False, elem_id="room-cue-repeat-until-stopped",
            info="Mit „Wiederholung beenden“ geht es zur gewählten Übergabe. Ein ausdrücklicher Stopp nutzt „Beim Stoppen“.")
        repetitions = gr.Number(label="Durchläufe", value=1, precision=0, minimum=1,
                                info="1 führt die Schritte einmal aus. Mehrere Durchläufe können normal gestoppt werden.",
                                elem_id="room-cue-repetitions")
        handoff = gr.Dropdown(label="Danach an einen Ablauf übergeben", choices=[finish], value=no_handoff,
                              info="Der gewählte Ablauf übernimmt nach dem letzten Schritt. "
                                   "Der bisherige Ablauf endet vor der Übergabe.",
                              elem_id="room-cue-handoff")
        with gr.Row(visible=False) as result_panel:
            result_source = gr.Dropdown(label="Ergebnis des Hintergrundablaufs", elem_id="room-cue-result-source",
                                        info="Dieser Wert wird beim regulären Abschluss zurückgegeben.")
            result_number = gr.Number(label="Feste Ergebniszahl", visible=False, precision=0,
                                      elem_id="room-cue-result-number")
            result_save = gr.Button("Ergebnis speichern", elem_id="room-cue-result-save")
        section = gr.Radio([("Ablauf", "steps"), ("Beim Stoppen", "on_cancel")],
                           value="steps", label="Aktionen bearbeiten", elem_id="room-cue-section")
        branch = gr.Dropdown(choices=[("Hauptablauf", ROOT_BRANCH)], value=ROOT_BRANCH,
                             label="Hauptablauf oder Zweig", elem_id="room-cue-branch",
                             info="Wähle den passenden Zweig oder Fall und bearbeite darunter die Aktionen.", visible=False)
        step = gr.Dropdown(label="Vorhandener Schritt", elem_id="room-cue-step")
        with gr.Row():
            kind = gr.Dropdown(choices=kinds, value=kinds[0], label="Aktion im Hintergrundablauf",
                               elem_id="room-cue-action")
            target = gr.Dropdown(label="Ton", elem_id="room-cue-target")
            source_value = gr.Dropdown(label="Wert übernehmen aus", visible=False, elem_id="room-cue-source")
            amount = gr.Number(label="Wert", value=1, precision=0, visible=False, elem_id="room-cue-value")
            first = gr.Number(label="Erster Palettenplatz", value=0, precision=0, visible=False,
                              elem_id="room-cue-extra-value")
            last = gr.Number(label="Letzter Palettenplatz", value=255, precision=0, visible=False)
            color = gr.Textbox(label="Farbe", visible=False, elem_id="room-cue-color")
            right_value = gr.Dropdown(label="Zweiter Wert oder Zahl", visible=False,
                                      elem_id="room-cue-calculation-right")
            comparison = gr.Dropdown(label="Vergleich", choices=COMPARISONS, value="==",
                                     visible=False, elem_id="room-cue-comparison")
        with gr.Row():
            add = gr.Button("Schritt hinzufügen", elem_id="room-cue-add")
            replace_step = gr.Button("Schritt ersetzen", elem_id="room-cue-replace")
            remove = gr.Button("Schritt entfernen")
            up = gr.Button("Schritt nach oben", elem_id="room-cue-step-up")
            down = gr.Button("Schritt nach unten")
        status = gr.Textbox(label="Hintergrundablauf-Status", interactive=False, elem_id="room-cue-status")
        snapshot = gr.State(None)
        from .studio_nested_cue_input_controls import build_nested_cue_input_controls
        bind_call_inputs = build_nested_cue_input_controls(gr)

    def bind(native, room):
        bind_call_inputs(native, room, cue, section, step, branch, status, _branch_at)

        def room_result_view(document, item):
            if item is None:
                return (gr.update(visible=False), gr.update(value=None, choices=[]),
                        gr.update(visible=False, value=None))
            value = item.result_value
            numeric = type(value) is int
            selection = ("number" if numeric else "none" if value is None
                         else value if value.startswith("local:") else "var:" + value)
            choices = [("Kein Ergebnis", "none"), ("Feste Zahl", "number"),
                       *((name, "var:" + name) for name in game_variable_names(document)),
                       *cue_temporary_choices(document, item.room, item.id)]
            return (gr.update(visible=True),
                    gr.update(label=f"Ergebnis von {item.label}", choices=choices, value=selection),
                    gr.update(visible=numeric, value=value if numeric else None))

        def view(raw, selected_room, selected_cue, selected_section, selected_step, loaded, selected_branch=ROOT_BRANCH,
                 *, activate=False, user_selection=False):
            document = parse_document(raw) if raw else None
            cues = tuple(item for item in document.room_cues if item.room == selected_room) if document else ()
            picker_value = selected_cue
            # A passive refresh can have captured a stale dropdown before a
            # save or explicit selection. The loaded identity is authoritative
            # within the same room; only the picker input/clear can change it.
            if not activate and not user_selection and loaded is not None:
                if loaded[0] == selected_room:
                    selected_cue = loaded[2]
                else:
                    # Cue1 (etc.) is local to a room, not a global identity.
                    selected_cue = None
            item = next((value for value in cues if value.id == selected_cue), None)
            selected_cue = item.id if item else None
            different_cue = loaded is None or (loaded[0], loaded[2]) != (selected_room, selected_cue)
            lists = _branch_lists(getattr(item, selected_section, ()) if item else ())
            selected_branch = (selected_branch if selected_branch in lists and (activate or not different_cue)
                               else ROOT_BRANCH)
            _, _, actions = lists[selected_branch]
            identity = (selected_room, cues, selected_cue, selected_section,
                        tuple(value for value in document.room_cues if value.scope == "game") if document else (),
                        selected_branch)
            if identity == loaded:
                if picker_value != selected_cue:
                    return (gr.update(choices=[(value.label, value.id) for value in cues],
                                      value=selected_cue), *((gr.skip(),) * (len(outputs) - 1)))
                return (gr.skip(),) * len(outputs)
            labels = {item.id: item.label for item in document.state_lists} if document else {}
            cue_labels = {entry.id: entry.label for entry in cue_handoff_targets(item, document.room_cues)} if item else {}
            options = [(f"{i+1}. {_describe(action, {**labels, **cue_labels})}", i) for i, action in enumerate(actions)]
            # Selecting an existing cue may load its title. A passive project,
            # section or room refresh with no cue must not erase a typed name.
            name = item.label if item is not None and different_cue else gr.skip()
            selected_trigger = gr.skip()
            selected_scope = gr.skip()
            selected_continues = gr.skip()
            selected_overlaps = gr.skip()
            selected_handoff = gr.skip()
            selected_repetitions = gr.skip()
            selected_repeat_mode = gr.skip()
            selected_feedback = gr.skip()
            selected_inventory = gr.skip()
            selected_zone = gr.skip()
            selected_zone_actor = gr.skip()
            if item is not None and (activate or different_cue):
                mode = (f"zone-{item.zone_trigger.edge}" if item.zone_trigger is not None
                        else f"scene-{item.scene_boundary_trigger}" if item.scene_boundary_trigger is not None
                        else f"save-load-{item.save_load_trigger}" if item.save_load_trigger is not None
                        else "unhandled-action" if item.start_on_unhandled_action
                        else "inventory-update" if item.start_on_inventory_update
                        else "game-start" if item.start_on_game else "exit" if item.start_on_exit
                        else "entry" if item.start_on_entry else "manual")
                selected_trigger = gr.update(choices=trigger_choices(item.scope), value=mode)
                zones, actors = zone_choices(document, selected_room)
                edge = item.zone_trigger
                selected_zone = gr.update(choices=zones, value=edge.box if edge else None, visible=edge is not None)
                selected_zone_actor = gr.update(choices=actors, value=(edge.actor or "player") if edge else "player",
                                                visible=edge is not None)
                selected_scope = item.scope
                selected_continues = item.continue_during_scene
                selected_overlaps = item.allow_parallel_starts
                selected_repetitions = gr.update(value=item.repetitions, interactive=not item.repeat_until_stopped)
                selected_repeat_mode = item.repeat_until_stopped
                selected_feedback = gr.update(choices=feedback_choices(document),
                                              value=item.unhandled_action_verb or any_feedback_verb,
                                              visible=item.start_on_unhandled_action)
                selected_inventory = gr.update(choices=inventory_choices(document, selected_room),
                                               value=item.inventory_update_item or any_inventory_item,
                                               visible=item.start_on_inventory_update)
                selected_handoff = gr.update(choices=handoff_choices(document, selected_room, item.scope),
                                             value=item.handoff_to or no_handoff)
            elif item is None and (user_selection or activate or loaded is None):
                selected_trigger = gr.update(choices=trigger_choices("room"), value="manual")
                selected_scope = "room"
                selected_continues = False
                selected_overlaps = False
                selected_repetitions = gr.update(value=1, interactive=True)
                selected_repeat_mode = False
                selected_zone = gr.update(choices=[], value=None, visible=False)
                selected_zone_actor = gr.update(choices=zone_choices(document, selected_room)[1],
                                                value="player", visible=False)
                selected_feedback = gr.update(choices=feedback_choices(document), value=any_feedback_verb, visible=False)
                selected_inventory = gr.update(value=any_inventory_item, visible=False)
                selected_handoff = gr.update(choices=handoff_choices(document, selected_room, "room"),
                                             value=no_handoff)
            pick = gr.update(choices=[(value.label, value.id) for value in cues],
                             value=item.id if item else None)
            # A step index belongs to the selected routine. Carrying index 1
            # into another routine would look selected without ever loading
            # that routine's fields when the author opens the same index.
            retain_step = (activate or (not different_cue and loaded[3] == selected_section
                                        and loaded[5] == selected_branch)) and selected_step in range(len(actions))
            return (pick, name, gr.update(choices=options,
                    value=selected_step if retain_step else None), identity, selected_scope,
                    selected_trigger, selected_continues, selected_overlaps, selected_handoff, selected_repetitions,
                    selected_repeat_mode, selected_feedback, selected_inventory, selected_zone, selected_zone_actor,
                    gr.update(choices=[(fields[0], key) for key, fields in lists.items()],
                                                    value=selected_branch, visible=len(lists) > 1), *room_result_view(document, item))

        inputs = [native, room, cue, section, step, snapshot, branch]
        outputs = [cue, label, step, snapshot, scope, trigger, continues, overlaps, handoff, repetitions,
                   repeat_until_stopped, feedback_verb, inventory_item, zone_box, zone_actor, branch,
                   result_panel, result_source, result_number]
        repeat_until_stopped.input(lambda enabled: gr.update(interactive=not enabled),
                                   [repeat_until_stopped], [repetitions], queue=False, show_progress="hidden")
        gr.on([native.change, room.change, section.input, branch.input], view, inputs, outputs,
              trigger_mode="always_last", show_progress="hidden",
              concurrency_id="room-cue-editor", concurrency_limit=1)

        def select_cue(raw, selected_room, selected_cue, selected_section, selected_step, loaded, selected_branch):
            return view(raw, selected_room, selected_cue, selected_section, selected_step,
                        loaded, selected_branch, user_selection=True)

        cue.input(select_cue, inputs, outputs, show_progress="hidden",
                  concurrency_id="room-cue-editor", concurrency_limit=1)
        def clear_cue(raw, selected_room, selected_section):
            picker, _, *details = view(raw, selected_room, None, selected_section, None,
                                       None, activate=True)
            return picker, "", *details, "Neuer Ablauf bereit."

        clear.click(clear_cue, [native, room, section], [*outputs, status], show_progress="hidden",
                    concurrency_id="room-cue-editor", concurrency_limit=1)

        def scope_actions(mode, current, part, repeats, until_stopped, inline_departure):
            actions = ("Warten", DIALOGUE_WAIT_KIND, DIALOGUE_STOP_KIND, *variable_kinds, *PUZZLE_FLAG_ACTIONS, *CUE_TEMPORARY_LABELS, *DECISION_ACTIONS, *GAMEPLAY_CONTROL_LABELS.values(), *queue_kinds, *CUE_CONTROL_ACTIONS) if mode == "game" else kinds
            if part == "steps" and (until_stopped or (type(repeats) in (int, float) and repeats > 1)):
                actions = (*actions, *CUE_REPEAT_ACTIONS)
            if part == "on_cancel":
                actions = tuple(action for action in actions if action not in (CAPTURE_CUE_VALUE_KIND, *DECISION_ACTIONS, AUTHORED_PLAYER_COMMAND_KIND, *queue_kinds, *CUE_TEMPORARY_LABELS, *CUE_CONTROL_ACTIONS, ROOM_NOTICE_KIND, "Auf Actor warten", WAIT_ACTOR_REDRAW_KIND))
            if part == "on_cancel" or inline_departure:
                actions = tuple(action for action in actions if action not in (DIALOGUE_WAIT_KIND, ROOM_CUE_WAIT))
            return gr.update(choices=actions, **({} if current in actions else {"value": actions[0]}))

        def zone_visibility(start):
            return gr.update(visible=start in zone_modes), gr.update(visible=start in zone_modes)

        trigger.change(zone_visibility, [trigger], [zone_box, zone_actor], queue=False, show_progress="hidden")

        def load_zone_choices(raw, selected_room, start):
            if start not in zone_modes:
                return gr.skip(), gr.skip()
            boxes, actors = zone_choices(parse_document(raw) if raw else None, selected_room)
            return gr.update(choices=boxes), gr.update(choices=actors)

        trigger.input(load_zone_choices, [native, room, trigger], [zone_box, zone_actor],
                      queue=False, show_progress="hidden")

        def show_feedback_verb(raw, mode, start):
            if (mode, start) != ("game", "unhandled-action"):
                return gr.update(visible=False)
            return gr.update(choices=feedback_choices(parse_document(raw) if raw else None), visible=True)

        gr.on([scope.change, trigger.change], show_feedback_verb, [native, scope, trigger],
              [feedback_verb], queue=False, show_progress="hidden")

        def show_inventory_item(raw, selected_room, mode, start):
            if (mode, start) != ("game", "inventory-update"):
                return gr.update(visible=False)
            return gr.update(choices=inventory_choices(parse_document(raw) if raw else None, selected_room),
                             visible=True)

        gr.on([scope.change, trigger.change], show_inventory_item, [native, room, scope, trigger],
              [inventory_item], queue=False, show_progress="hidden")

        def scope_trigger_options(mode, previous):
            choices = trigger_choices(mode)
            return gr.update(choices=choices,
                             value=previous if previous in {key for _, key in choices} else "manual")

        scope.input(scope_trigger_options, [scope, trigger], [trigger], queue=False, show_progress="hidden")

        def scope_handoff_options(raw, selected_room, mode, current):
            choices = handoff_choices(parse_document(raw) if raw else None, selected_room, mode)
            return gr.update(choices=choices, value=current if current in dict(choices).values() else no_handoff)

        scope.input(scope_handoff_options, [native, room, scope, handoff], [handoff],
                    queue=False, show_progress="hidden")

        def basic_operands(raw, selected_room, selected_kind, value=None, number=None, start=None, end=None, text=None,
                     source=None, operator=None, selected_cue=None):
            document = parse_document(raw) if raw else None
            area = next((r for r in document.rooms if r.name == selected_room), None) if document else None
            if selected_kind in CUE_CONTROL_ACTIONS:
                current = next((entry for entry in document.room_cues
                                if (entry.room, entry.id) == (selected_room, selected_cue)), None) if document else None
                targets = [(entry.label + (" (spielweit)" if entry.scope == "game" else ""), entry.id)
                           for entry in cue_handoff_targets(current, document.room_cues) if entry != current
                           and not (current.scope == "room" and current.start_on_exit and entry.scope == "room")] if current else []
                return (gr.update(label="Zielablauf", choices=targets, value=value if value in dict(targets).values() else None,
                                  allow_custom_value=False, visible=True),
                        gr.update(label="Höchstens Sekunden warten", value=number if number else 10,
                                  visible=selected_kind == ROOM_CUE_WAIT),
                        *(gr.update(visible=False) for _ in range(5)))
            if selected_kind in PUZZLE_FLAG_ACTIONS:
                names = [(puzzle_flag_label(name), puzzle_flag_label(name)) for name in puzzle_flag_names(document)] if document else []
                return (gr.update(label="Spielmarke wählen oder benennen", choices=names, value=value,
                                  allow_custom_value=True, visible=True),
                        *(gr.update(visible=False) for _ in range(5)), gr.update(visible=False))
            if selected_kind in CUE_TEMPORARY_LABELS:
                if selected_cue is None:
                    return (gr.skip(),) * (len(operand_outputs) - 1)
                current = next((entry for entry in document.room_cues
                                if (entry.room, entry.id) == (selected_room, selected_cue)), None) if document else None
                local_choices = tuple(room_cue_temporaries(current)) if current else ()
                modes = CUE_TEMPORARY_LABELS
                mode = modes[selected_kind]
                global_choices = [(name, "var:" + name) for name in game_variable_names(document)] if document else []
                writing_result = mode == "publish"
                return (gr.update(label="Spielwert speichern in" if writing_result else "Temporärer Ablaufwert",
                                  choices=global_choices if writing_result else local_choices, value=value,
                                  allow_custom_value=True, visible=True),
                        gr.update(label="Änderung um" if mode == "add" else "Neuer Wert",
                                  visible=mode in ("set", "add"), value=number if number is not None else 0),
                        *(gr.update(visible=False) for _ in range(3)),
                        gr.update(label="Temporärer Ablaufwert" if writing_result else "Spielwert beim Start merken",
                                  choices=local_choices if writing_result else global_choices, value=source, allow_custom_value=False,
                                  visible=mode in ("start-value", "publish")),
                        gr.update(visible=False))
            if selected_kind in DECISION_ACTIONS:
                values = cue_decision_choices(document, selected_room, selected_cue)
            if selected_kind == CASES_CUE_KIND:
                return (gr.update(label="Wert prüfen", choices=values, value=value,
                                  allow_custom_value=False, visible=True),
                        *(gr.update(visible=False) for _ in range(3)),
                        gr.update(label="Fallwerte, durch Kommas getrennt",
                                  placeholder="Zum Beispiel: 1, 2, 3", value=text or "", visible=True),
                        gr.update(choices=[], visible=False), gr.update(visible=False))
            if selected_kind in CONDITION_ACTIONS:
                choices = [("Feste Zahl", "literal"), *values]
                rhs = source if source in dict(choices).values() else "literal"
                flags = puzzle_flag_form_choices(document) if document else []
                visible = not _flag_condition_choice(value)
                return (gr.update(label="Wert oder Spielmarke prüfen", choices=[*values, *flags], value=value,
                                  allow_custom_value=False, visible=True),
                        gr.update(label="Vergleichszahl", value=number if number is not None else 0,
                                  visible=visible and rhs == "literal"),
                        *[gr.update(visible=False) for _ in range(3)],
                        gr.update(label="Vergleichen mit", choices=choices, value=rhs, visible=visible, allow_custom_value=False),
                        gr.update(label="Vergleich", choices=COMPARISONS, value=operator if operator in OPERATORS else "==", visible=visible))
            sound = selected_kind in SOUND_EFFECT_KINDS
            player_command = selected_kind == AUTHORED_PLAYER_COMMAND_KIND
            obj = selected_kind == "Objektzustand setzen"
            actor_action = selected_kind in CUE_ACTOR_ACTIONS
            walk = selected_kind == "Actor laufen lassen"
            transfer = selected_kind in ROOM_PALETTE_TRANSFER_LABELS.values()
            copy_color = selected_kind == ROOM_PALETTE_TRANSFER_LABELS["copy"]
            lighting = selected_kind in (ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND)
            variable = selected_kind in variable_kinds
            capture = selected_kind == CAPTURE_CUE_VALUE_KIND
            copy = capture or selected_kind == COPY_GAME_VALUE_KIND
            random = selected_kind == "Spielvariable zufällig setzen"
            names = game_variable_names(document) if variable and document else ()
            scalar_values = [(name, "var:" + name) for name in names]
            values = [*scalar_values, *state_value_choices(document.state_lists, names)] if variable and document else []
            choices = ([(name, name) for name in room_action_sound_ids(raw, selected_room)] if sound and area else
                       [(f"{h.label} ({h.id})", h.id) for h in area.hotspots] if (obj or player_command) and area else
                       [(f"{actor.display_name or actor.id} ({actor.id})", actor.id) for actor in document.actors]
                       if actor_action and document else values)
            return (gr.update(choices=choices, label=("Spielwert wählen oder Namen eingeben" if variable else "Ton" if sound else "Figur" if actor_action else "Objekt"),
                              allow_custom_value=variable, value=value if value in dict(choices).values() else None,
                              visible=sound or obj or variable or player_command or actor_action),
                    gr.update(label={"Warten": "Sekunden", FRAME_WAIT_KIND: "Spielbilder (0–65535)", ROOM_COLOR_KIND: "Palettenplatz",
                                     ROOM_BRIGHTNESS_KIND: "Helligkeitsfaktor", "Spielvariable setzen": "Neuer Wert",
                                     "Spielvariable ändern": "Änderung um", "Spielvariable zufällig setzen": "Kleinster Zufallswert"}.get(selected_kind, "Objektzustand"),
                              value=number if number is not None else (255 if selected_kind == ROOM_BRIGHTNESS_KIND else 1),
                              visible=obj or (variable and not copy) or selected_kind in ("Warten", FRAME_WAIT_KIND, ROOM_COLOR_KIND, ROOM_BRIGHTNESS_KIND)),
                    gr.update(label="Ziel X im Raum" if walk else "Größter Zufallswert" if random else "Farbquelle" if copy_color else "Erster Palettenplatz",
                              value=0 if start is None else start, visible=lighting or random or transfer or walk),
                    gr.update(label="Ziel Y im Raum" if walk else "Farbziel" if copy_color else "Zweiter Palettenplatz" if transfer else "Letzter Palettenplatz",
                              value=(0 if walk else 255) if end is None else end, visible=lighting or transfer or walk),
                    gr.update(label="Meldungstext" if selected_kind == ROOM_NOTICE_KIND else
                              "Farbe (Hex)" if selected_kind == ROOM_COLOR_KIND else "Rot-, Grün- und Blaufaktor",
                              value=text if text is not None else ("" if selected_kind == ROOM_NOTICE_KIND else
                                                                   "#ffffff" if selected_kind == ROOM_COLOR_KIND else "255, 255, 255"),
                              placeholder=None,
                              visible=selected_kind in (ROOM_COLOR_KIND, ROOM_TINT_KIND, ROOM_NOTICE_KIND)),
                    gr.update(label="Spielverb" if player_command
                              else "Spielwert beim Start merken" if capture else "Wert übernehmen aus",
                              choices=[(label, name) for name, label in AUTHORED_PLAYER_VERBS.items()] if player_command
                              else scalar_values if capture else values,
                              value=source if copy or player_command else None, visible=copy or player_command,
                              allow_custom_value=False),
                    gr.update(visible=False))

        def operands(raw, selected_room, selected_kind, value=None, number=None, start=None, end=None, text=None,
                     source=None, operator=None, selected_cue=None, right=None, part="steps"):
            if selected_kind != CALCULATE_GAME_VALUE_KIND:
                return (*basic_operands(raw, selected_room, selected_kind, value, number, start, end,
                                        text, source, operator, selected_cue), gr.update(visible=False))
            document = parse_document(raw) if raw else None
            names = game_variable_names(document) if document else ()
            values = [(name, "var:" + name) for name in names]
            if document:
                values += state_value_choices(document.state_lists, names) + grid_value_choices(document.state_grids)
            if part == "steps":
                values += cue_temporary_choices(document, selected_room, selected_cue)
            return (gr.update(label="Ergebnis speichern in", choices=values, value=value,
                              allow_custom_value=False, visible=True),
                    *(gr.update(visible=False) for _ in range(4)),
                    gr.update(label="Erster Wert oder Zahl", choices=values, value=source,
                              allow_custom_value=True, visible=True),
                    gr.update(label="Rechenart", choices=CALCULATION_OPERATORS, value=text or "+", visible=True),
                    gr.update(choices=values, value=right, allow_custom_value=True, visible=True))

        operand_outputs = [target, amount, first, last, color, source_value, comparison, right_value]

        def condition_field_visibility(selected_kind, selected_target, source):
            if selected_kind not in CONDITION_ACTIONS:
                return gr.skip(), gr.skip(), gr.skip()
            visible = not _flag_condition_choice(selected_target)
            return gr.update(visible=visible and source == "literal"), gr.update(visible=visible), gr.update(visible=visible)

        gr.on([target.input, source_value.input], condition_field_visibility,
              [kind, target, source_value], [amount, source_value, comparison],
              queue=False, show_progress="hidden")

        def refresh_action_scope(raw, selected_room, mode, current, part, selected_cue):
            document = parse_document(raw) if raw else None
            active = next((entry for entry in document.room_cues
                           if (entry.room, entry.id) == (selected_room, selected_cue)), None) if document else None
            update = scope_actions(mode, current, part, active.repetitions if active else 1,
                                   active.repeat_until_stopped if active else False,
                                   bool(active and mode == "room" and active.start_on_exit))
            next_kind = update.get("value")
            return (update, *(operands(raw, selected_room, next_kind, selected_cue=selected_cue, part=part) if next_kind else
                              (gr.skip(),) * len(operand_outputs)))

        gr.on([scope.change, section.input, cue.change, native.change], refresh_action_scope, [native, room, scope, kind, section, cue],
              [kind, *operand_outputs], queue=False, show_progress="hidden")
        def select_action_kind(raw, selected_room, selected_kind, selected_cue, part):
            if selected_kind in CUE_TEMPORARY_LABELS:
                return (gr.skip(),) * len(operand_outputs)
            return operands(raw, selected_room, selected_kind, selected_cue=selected_cue, part=part)

        gr.on([kind.input, room.change], select_action_kind, [native, room, kind, cue, section], operand_outputs,
              trigger_mode="always_last", show_progress="hidden")

        def select_decision_cue(raw, selected_room, selected_kind, selected_cue, part):
            if selected_kind not in (*DECISION_ACTIONS, *CUE_CONTROL_ACTIONS, CALCULATE_GAME_VALUE_KIND):
                return (gr.skip(),) * len(operand_outputs)
            return operands(raw, selected_room, selected_kind, selected_cue=selected_cue, part=part)

        cue.input(select_decision_cue, [native, room, kind, cue, section], operand_outputs, show_progress="hidden")

        def refresh_temporary_operands(raw, selected_room, selected_kind, selected_cue,
                                        previous_target=None, previous_source=None):
            if selected_kind not in CUE_TEMPORARY_LABELS or selected_cue is None:
                return (gr.skip(),) * len(operand_outputs)
            view = operands(raw, selected_room, selected_kind, selected_cue=selected_cue)
            target_keys = [item[1] if isinstance(item, tuple) else item for item in view[0]["choices"]]
            source_keys = [item[1] if isinstance(item, tuple) else item for item in view[5]["choices"]]
            # Do not silently drop a valid selected local just because the
            # author switches from assigning it to incrementing it.
            view[0]["value"] = (previous_target if previous_target in target_keys
                                else target_keys[0] if len(target_keys) == 1 else None)
            view[5]["value"] = previous_source if previous_source in source_keys else None
            return view

        gr.on([kind.input, cue.input], refresh_temporary_operands, [native, room, kind, cue, target, source_value],
              operand_outputs, queue=False, show_progress="hidden")

        def refresh_variable_choices(raw, selected_room, selected_kind, selected_cue, part):
            if selected_kind not in (*variable_kinds, *PUZZLE_FLAG_ACTIONS, *DECISION_ACTIONS, *CUE_TEMPORARY_LABELS):
                return gr.skip(), gr.skip(), gr.skip()
            if selected_kind in CUE_TEMPORARY_LABELS and selected_cue is None:
                return gr.skip(), gr.skip(), gr.skip()
            target_values, _, _, _, _, source_values, _, right_values = operands(
                raw, selected_room, selected_kind, selected_cue=selected_cue, part=part)
            right_choices = gr.update(choices=right_values["choices"]) if selected_kind == CALCULATE_GAME_VALUE_KIND else gr.skip()
            return gr.update(choices=target_values["choices"]), gr.update(choices=source_values["choices"]), right_choices

        native.change(refresh_variable_choices, [native, room, kind, cue, section], [target, source_value, right_value],
                      trigger_mode="always_last", show_progress="hidden")

        def selected(raw, selected_room, selected_cue, selected_section, number, selected_branch=ROOT_BRANCH):
            if not raw or type(number) is not int:
                return (gr.skip(),) * (1 + len(operand_outputs))
            found = _branch_at(raw, selected_room, selected_cue, selected_section).get(selected_branch)
            actions = found[2] if found else ()
            if number not in range(len(actions)):
                return (gr.skip(),) * (1 + len(operand_outputs))
            fields = _step_fields(actions[number])
            resource = fields[1] if fields[0] in CUE_ACTOR_ACTIONS else fields[3]
            return (fields[0], *operands(raw, selected_room, fields[0], resource, fields[4], fields[5],
                                         fields[6], fields[8] if len(fields) > 8 else None, fields[1], fields[7], selected_cue, fields[2], selected_section))

        # A branch refresh can replace Gradio's list of choices while a
        # click is in flight. Validate the received index against the active
        # branch in selected(), not against the transient dropdown choices.
        step.input(selected, [native, room, cue, section, step, branch], [kind, *operand_outputs],
                   preprocess=False, trigger_mode="always_last", show_progress="hidden")

        def name_action(raw, selected_room, selected_cue, name, selected_section, number, mode, loaded,
                        selected_scope=None, continue_during_scene=None, allow_parallel_starts=None,
                        selected_handoff=None, repetitions=None, repeat_mode=None, selected_feedback=None,
                        selected_inventory=None, selected_zone=None, selected_zone_actor=None):
            try:
                if mode not in {key for _, key in trigger_choices(selected_scope)}:
                    raise ValueError("Bitte wählen, wann der Ablauf startet.")
                if selected_cue is not None and (loaded is None or
                        (loaded[0], loaded[2]) != (selected_room, selected_cue)):
                    raise ValueError("Bitte den Hintergrundablauf erneut auswählen.")
                edge = ""
                if mode in zone_modes:
                    boxes, actors = zone_choices(parse_document(raw), selected_room)
                    if selected_zone not in {value for _, value in boxes}:
                        raise ValueError("Bitte eine Laufzone dieses Raums wählen.")
                    if selected_zone_actor not in {value for _, value in actors}:
                        raise ValueError("Bitte eine Figur für den Zonenwechsel wählen.")
                    edge = WalkZoneTrigger(mode.removeprefix("zone-"), selected_zone,
                                           None if selected_zone_actor == "player" else selected_zone_actor)
                new, cue_id = save_room_cue(raw, selected_room, selected_cue, name,
                                           start_on_entry=mode == "entry", scope=selected_scope,
                                           start_on_game=mode == "game-start", start_on_exit=mode == "exit",
                                           start_on_inventory_update=mode == "inventory-update",
                                           inventory_update_item=(selected_inventory if mode == "inventory-update"
                                                                  and selected_inventory not in (None, any_inventory_item)
                                                                  else ""),
                                           start_on_unhandled_action=mode == "unhandled-action",
                                           unhandled_action_verb=(selected_feedback if mode == "unhandled-action"
                                                                  and selected_feedback not in (None, any_feedback_verb)
                                                                  else ""),
                                           scene_boundary_trigger=(mode.removeprefix("scene-")
                                                                   if mode in ("scene-start", "scene-end") else ""),
                                           save_load_trigger=(mode.removeprefix("save-load-")
                                                              if mode.startswith("save-load-") else ""),
                                           zone_trigger=edge, continue_during_scene=continue_during_scene,
                                           allow_parallel_starts=allow_parallel_starts,
                                           handoff_to="" if selected_handoff == no_handoff else selected_handoff,
                                           repetitions=repetitions, repeat_until_stopped=repeat_mode)
                # The new-cue form may still receive the previous cue's
                # index before its now-empty dropdown has settled.
                selected_number = number if selected_cue is not None else None
                return (new, *view(new, selected_room, cue_id, selected_section, selected_number, None, activate=True),
                        "Hintergrundablauf gespeichert.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        def delete_action(raw, selected_room, selected_cue, selected_section):
            try:
                new = remove_room_cue(raw, selected_room, selected_cue)
                choice, _, *details = view(new, selected_room, None, selected_section, None, None, activate=True)
                return (new, choice, "", *details,
                        "Hintergrundablauf gelöscht.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        results = [native, *outputs, status]
        save.click(name_action, [native, room, cue, label, section, step, trigger, snapshot, scope, continues, overlaps, handoff, repetitions, repeat_until_stopped, feedback_verb, inventory_item, zone_box, zone_actor], results,
                   preprocess=False, concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")
        delete.click(delete_action, [native, room, cue, section], results,
                     concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")

        result_source.input(lambda selected: gr.update(visible=selected == "number"),
                            [result_source], [result_number], queue=False, show_progress="hidden")

        def save_room_result_value(raw, selected_room, selected_cue, part, number, loaded,
                                   selected_branch, source, value):
            if not loaded or (loaded[0], loaded[2]) != (selected_room, selected_cue) or not selected_cue:
                raise gr.Error("Bitte den gewählten Hintergrundablauf abwarten.")
            document = parse_document(raw)
            item = next((cue for cue in document.room_cues if cue.room == selected_room and cue.id == selected_cue), None)
            if item is None or item not in loaded[1]:
                raise gr.Error("Der gewählte Hintergrundablauf hat sich geändert. Bitte erneut auswählen.")
            if source == "number":
                if type(value) not in (int, float) or not isfinite(value) or int(value) != value:
                    raise gr.Error("Bitte eine ganze Ergebniszahl eingeben.")
                operand = int(value)
            elif source == "none":
                operand = None
            elif source in {"var:" + name for name in game_variable_names(document)}:
                operand = source[4:]
            elif source in {key for _, key in cue_temporary_choices(document, selected_room, selected_cue)}:
                operand = source
            else:
                raise gr.Error("Bitte einen vorhandenen Wert für das Ergebnis wählen.")
            try:
                new = set_room_cue_result(raw, selected_room, selected_cue, operand)
                return (new, *view(new, selected_room, selected_cue, part, number, None,
                                   selected_branch, activate=True), "Ergebnis gespeichert.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        result_save.click(save_room_result_value,
                          [native, room, cue, section, step, snapshot, branch, result_source, result_number],
                          results, concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")

        def edit_operation(operation):
            def apply(raw, selected_room, selected_cue, selected_section, number, selected_kind,
                      resource, value, start, end, text, source=None, operator="==",
                      selected_branch=ROOT_BRANCH, loaded_snapshot=None, calculation_right=None):
                try:
                    selected_branch = ROOT_BRANCH if selected_branch is None else selected_branch
                    if not selected_cue or not loaded_snapshot or (
                            loaded_snapshot[0], loaded_snapshot[2], loaded_snapshot[3]) != (
                            selected_room, selected_cue, selected_section):
                        raise ValueError("Bitte den gewählten Hintergrundablauf abwarten.")
                    lists = _branch_at(raw, selected_room, selected_cue, selected_section)
                    if selected_branch not in lists or loaded_snapshot[5] != selected_branch:
                        raise ValueError("Bitte den Zweig erneut auswählen.")
                    _, path, _ = lists[selected_branch]
                    if selected_kind in variable_kinds and isinstance(resource, str) and not resource.startswith("var:"):
                        resource = "var:" + resource.strip()
                    new = edit_room_cue_action(raw, selected_room, selected_cue, selected_section,
                                              operation, number, kind=selected_kind, target_id=resource,
                                              amount=value, x=start, y=end, subtitle=text, source=source, comparison=operator,
                                              branch_path=path, calculation_right=calculation_right)
                    position = (number + (-1 if operation == "up" else 1)
                                if operation in ("up", "down") and type(number) is int else number)
                    choice, _, action, loaded, *other, branches = view(
                        new, selected_room, selected_cue, selected_section, position, None,
                        selected_branch, activate=True)
                    count = len(action["choices"])
                    return (new, choice, gr.skip(), action, loaded, *(gr.skip() for _ in other), branches,
                            f"Aktionen gespeichert: {count} {'Schritt' if count == 1 else 'Schritte'}.")
                except ValueError as exc:
                    raise gr.Error(str(exc)) from exc
            return apply

        for button, operation in ((add, "append"), (replace_step, "replace"), (remove, "remove"),
                                  (up, "up"), (down, "down")):
            # Switching actions can leave a hidden dropdown holding a token
            # from the previous action. The typed editor validates only the
            # chosen action's operands and rejects invalid model data.
            button.click(edit_operation(operation), [native, room, cue, section, step, kind, *operand_outputs[:-1], branch, snapshot, right_value],
                         results, preprocess=False, concurrency_id="room-cue-editor", concurrency_limit=1,
                         show_progress="hidden")

    return bind

