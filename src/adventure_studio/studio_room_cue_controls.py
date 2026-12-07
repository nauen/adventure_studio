"""Normal room interaction controls for a named background action list."""

from .scumm_project import parse_document
from .studio_sequences import (
    ROOM_BRIGHTNESS_KIND, ROOM_COLOR_KIND, ROOM_TINT_KIND, _describe, _step_fields,
    edit_room_cue_action, remove_room_cue, room_action_sound_ids, save_room_cue,
)


def build_room_cue_controls(gr):
    kinds = ("Sound starten", "Sound stoppen", "Objektzustand setzen", "Warten",
             ROOM_COLOR_KIND, ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND)
    with gr.Group(elem_id="room-cue-editor"):
        gr.Markdown("### Hintergrundabläufe\nDiese Schritte laufen, während das Spiel bedienbar bleibt. "
                    "Sie können durch eine Interaktion oder automatisch beim Betreten starten. "
                    "„Beim Stoppen“ gilt auch beim Verlassen des Raums.")
        with gr.Row():
            cue = gr.Dropdown(label="Hintergrundablauf", elem_id="room-cue-select")
            label = gr.Textbox(label="Name des Hintergrundablaufs", elem_id="room-cue-name")
            clear = gr.Button("Neuer Ablauf")
            save = gr.Button("Ablauf speichern", elem_id="room-cue-save")
            delete = gr.Button("Ablauf löschen")
        trigger = gr.Radio([("Durch eine Interaktion", "manual"), ("Beim Betreten", "entry")],
                           value="manual", label="Starten", elem_id="room-cue-trigger")
        section = gr.Radio([("Ablauf", "steps"), ("Beim Stoppen", "on_cancel")],
                           value="steps", label="Aktionen bearbeiten", elem_id="room-cue-section")
        step = gr.Dropdown(label="Vorhandener Schritt", elem_id="room-cue-step")
        with gr.Row():
            kind = gr.Dropdown(choices=kinds, value=kinds[0], label="Aktion im Hintergrundablauf",
                               elem_id="room-cue-action")
            target = gr.Dropdown(label="Ton", elem_id="room-cue-target")
            amount = gr.Number(label="Wert", value=1, precision=0, visible=False, elem_id="room-cue-value")
            first = gr.Number(label="Erster Palettenplatz", value=0, precision=0, visible=False)
            last = gr.Number(label="Letzter Palettenplatz", value=255, precision=0, visible=False)
            color = gr.Textbox(label="Farbe", visible=False, elem_id="room-cue-color")
        with gr.Row():
            add = gr.Button("Schritt hinzufügen", elem_id="room-cue-add")
            replace_step = gr.Button("Schritt ersetzen")
            remove = gr.Button("Schritt entfernen")
            up = gr.Button("Schritt nach oben")
            down = gr.Button("Schritt nach unten")
        status = gr.Textbox(label="Hintergrundablauf-Status", interactive=False, elem_id="room-cue-status")
        snapshot = gr.State(None)

    def bind(native, room):
        def view(raw, selected_room, selected_cue, selected_section, selected_step, loaded,
                 *, activate=False, user_selection=False):
            # A queued native refresh can still carry the empty picker from
            # before saving. Only an explicit user selection may clear it.
            if (not activate and not user_selection and loaded is not None
                    and loaded[0] == selected_room and loaded[2] is not None and selected_cue is None):
                return (gr.skip(),) * len(outputs)
            document = parse_document(raw) if raw else None
            cues = tuple(item for item in document.room_cues if item.room == selected_room) if document else ()
            item = next((value for value in cues if value.id == selected_cue), None)
            actions = getattr(item, selected_section, ()) if item else ()
            identity = (selected_room, cues, selected_cue, selected_section)
            if identity == loaded:
                return (gr.skip(),) * len(outputs)
            options = [(f"{i+1}. {_describe(action)}", i) for i, action in enumerate(actions)]
            # Selecting an existing cue may load its title. A passive project,
            # section or room refresh with no cue must not erase a typed name.
            different_cue = loaded is None or (loaded[0], loaded[2]) != (selected_room, selected_cue)
            name = item.label if item is not None and different_cue else gr.skip()
            selected_trigger = gr.skip()
            if item is not None and (activate or different_cue):
                selected_trigger = "entry" if item.start_on_entry else "manual"
            elif item is None and (user_selection or (loaded is not None and loaded[0] != selected_room)):
                selected_trigger = "manual"
            pick = gr.update(choices=[(value.label, value.id) for value in cues],
                             **({"value": item.id if item else None} if activate else {}))
            return (pick, name, gr.update(choices=options,
                    value=selected_step if selected_step in range(len(actions)) else None), identity, selected_trigger)

        inputs = [native, room, cue, section, step, snapshot]
        outputs = [cue, label, step, snapshot, trigger]
        gr.on([native.change, room.change, section.input], view, inputs, outputs,
              trigger_mode="always_last", show_progress="hidden")

        def select_cue(raw, selected_room, selected_cue, selected_section, selected_step, loaded):
            return view(raw, selected_room, selected_cue, selected_section, selected_step,
                        loaded, user_selection=True)

        cue.input(select_cue, inputs, outputs, show_progress="hidden")
        clear.click(lambda: (gr.update(value=None), "", gr.update(choices=[], value=None), None, "manual"),
                    [], outputs, show_progress="hidden")

        def operands(raw, selected_room, selected_kind, value=None, number=None, start=None, end=None, text=None):
            document = parse_document(raw) if raw else None
            area = next((r for r in document.rooms if r.name == selected_room), None) if document else None
            sound = selected_kind in ("Sound starten", "Sound stoppen")
            obj = selected_kind == "Objektzustand setzen"
            lighting = selected_kind in (ROOM_BRIGHTNESS_KIND, ROOM_TINT_KIND)
            choices = ([(name, name) for name in room_action_sound_ids(raw, selected_room)] if sound and area else
                       [(f"{h.label} ({h.id})", h.id) for h in area.hotspots] if obj and area else [])
            return (gr.update(choices=choices, label="Ton" if sound else "Objekt",
                              value=value if value in dict(choices).values() else None, visible=sound or obj),
                    gr.update(label={"Warten": "Sekunden", ROOM_COLOR_KIND: "Palettenplatz",
                                     ROOM_BRIGHTNESS_KIND: "Helligkeitsfaktor"}.get(selected_kind, "Objektzustand"),
                              value=number if number is not None else (255 if selected_kind == ROOM_BRIGHTNESS_KIND else 1),
                              visible=obj or selected_kind in ("Warten", ROOM_COLOR_KIND, ROOM_BRIGHTNESS_KIND)),
                    gr.update(value=0 if start is None else start, visible=lighting),
                    gr.update(value=255 if end is None else end, visible=lighting),
                    gr.update(label="Farbe (Hex)" if selected_kind == ROOM_COLOR_KIND else "Rot-, Grün- und Blaufaktor",
                              value=text if text is not None else ("#ffffff" if selected_kind == ROOM_COLOR_KIND else "255, 255, 255"),
                              visible=selected_kind in (ROOM_COLOR_KIND, ROOM_TINT_KIND)))

        operand_outputs = [target, amount, first, last, color]
        gr.on([kind.input, room.change], operands, [native, room, kind], operand_outputs,
              trigger_mode="always_last", show_progress="hidden")

        def selected(raw, selected_room, selected_cue, selected_section, number):
            if not raw or type(number) is not int:
                return (gr.skip(),) * 6
            matching = next((item for item in parse_document(raw).room_cues
                             if (item.room, item.id) == (selected_room, selected_cue)), None)
            actions = getattr(matching, selected_section, ()) if matching else ()
            if number not in range(len(actions)):
                return (gr.skip(),) * 6
            fields = _step_fields(actions[number])
            return (fields[0], *operands(raw, selected_room, fields[0], fields[3], fields[4], fields[5],
                                         fields[6], fields[8] if len(fields) > 8 else None))

        step.input(selected, [native, room, cue, section, step], [kind, *operand_outputs], show_progress="hidden")

        def name_action(raw, selected_room, selected_cue, name, selected_section, number, mode, loaded):
            try:
                if mode not in ("manual", "entry"):
                    raise ValueError("Bitte wählen, wann der Ablauf startet.")
                if selected_cue is not None and (loaded is None or
                        (loaded[0], loaded[2]) != (selected_room, selected_cue)):
                    raise ValueError("Bitte den Hintergrundablauf erneut auswählen.")
                new, cue_id = save_room_cue(raw, selected_room, selected_cue, name,
                                           start_on_entry=mode == "entry")
                return (new, *view(new, selected_room, cue_id, selected_section, number, None, activate=True),
                        "Hintergrundablauf gespeichert.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        def delete_action(raw, selected_room, selected_cue, selected_section):
            try:
                new = remove_room_cue(raw, selected_room, selected_cue)
                choice, _, action, loaded, _ = view(new, selected_room, None, selected_section, None, None, activate=True)
                return (new, choice, "", action, loaded, "manual", "Hintergrundablauf gelöscht.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        results = [native, *outputs, status]
        save.click(name_action, [native, room, cue, label, section, step, trigger, snapshot], results,
                   concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")
        delete.click(delete_action, [native, room, cue, section], results,
                     concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")

        def edit_operation(operation):
            def apply(raw, selected_room, selected_cue, selected_section, number, selected_kind,
                      resource, value, start, end, text):
                try:
                    new = edit_room_cue_action(raw, selected_room, selected_cue, selected_section,
                                              operation, number, kind=selected_kind, target_id=resource,
                                              amount=value, x=start, y=end, subtitle=text)
                    position = (number + (-1 if operation == "up" else 1)
                                if operation in ("up", "down") and type(number) is int else number)
                    choice, _, action, loaded, _ = view(new, selected_room, selected_cue, selected_section, position, None, activate=True)
                    count = len(action["choices"])
                    return (new, choice, gr.skip(), action, loaded, gr.skip(),
                            f"Aktionen gespeichert: {count} {'Schritt' if count == 1 else 'Schritte'}.")
                except ValueError as exc:
                    raise gr.Error(str(exc)) from exc
            return apply

        for button, operation in ((add, "append"), (replace_step, "replace"), (remove, "remove"),
                                  (up, "up"), (down, "down")):
            button.click(edit_operation(operation), [native, room, cue, section, step, kind, *operand_outputs],
                         results, concurrency_id="room-cue-editor", concurrency_limit=1, show_progress="hidden")

    return bind
