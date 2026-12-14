"""Ordinary room notice editor controls for further text and live values."""
from .scumm_room_notice import LIVE_NAME_PLACEHOLDERS, NoticePart

_REFERENCE_PREFIX = {"number": "var:", "caption": "caption:",
                     **{kind: kind + ":" for kind in LIVE_NAME_PLACEHOLDERS}}


def notice_name_choices(raw, room):
    if not raw:
        return []
    from .scumm_project import parse_document
    from .scumm_verb_presentation import SCREEN_VERBS

    document = parse_document(raw)
    objects = next((item.hotspots for item in document.rooms if item.name == room), ())
    icons = {binding.verb for binding in document.verb_icons}
    return [
        *((f"Objektname: {obj.label}", f"object-name:{obj.id}") for obj in objects),
        ("Figurenname: Spielfigur", "actor-name:Ego"),
        *((f"Figurenname: {actor.display_name or actor.id}", f"actor-name:{actor.id}")
          for actor in document.actors),
        *((f"Aktionsname: {label}", f"verb-name:{verb}") for verb, label in SCREEN_VERBS.items()
          if verb not in icons),
        *((f"Aktionsname: {verb.label}", f"verb-name:{verb.id}") for verb in document.custom_verbs),
    ]


def notice_part_reference(part):
    prefix = _REFERENCE_PREFIX.get(part.kind)
    return prefix + part.value if prefix is not None else None


def notice_part_from_choice(reference):
    if isinstance(reference, str):
        for kind, prefix in _REFERENCE_PREFIX.items():
            if reference.startswith(prefix):
                return NoticePart(kind, reference[len(prefix):])
    raise ValueError("Bitte einen vorhandenen Wert oder Namen wählen.")


def complete_notice_parts(prefix, reference, suffix, extra):
    """Keep the original single-value form intact when no extra part is used."""
    if not extra:
        return ()
    prefix_parts = (NoticePart("text", prefix),) if prefix else ()
    if reference is not None:
        prefix_parts += (notice_part_from_choice(reference),)
        if suffix:
            prefix_parts += (NoticePart("text", suffix),)
    return (*prefix_parts, *extra)


def part_label(part, labels=None):
    if part.kind == "text":
        return part.value
    if part.kind in LIVE_NAME_PLACEHOLDERS:
        selected = (labels or {}).get(notice_part_reference(part))
        if selected is not None:
            return f"[{selected}]"
        kind = {"actor-name": "Figurenname", "object-name": "Objektname", "verb-name": "Aktionsname"}[part.kind]
        return f"[{kind}: {part.value}]"
    return f"[{part.value}]"


def build_notice_composer(gr):
    with gr.Group(visible=False, elem_id="room-notice-composer") as panel:
        gr.Markdown("**Weitere Textbausteine**\n\nAktuelle Namen kommen aus dem Spiel. Hat eine Aktion gerade nur ein Bild oder ist ihr Textplatz nicht vorhanden, bleibt der Namensbaustein leer.")
        with gr.Row():
            text = gr.Textbox(label="Textbaustein", elem_id="room-notice-part-text")
            source = gr.Dropdown(label="Aktueller Wert oder Name", elem_id="room-notice-part-value")
        with gr.Row():
            add_text = gr.Button("Text hinzufügen", elem_id="room-notice-part-add-text")
            add_value = gr.Button("Wert oder Namen hinzufügen", elem_id="room-notice-part-add-value")
        preview = gr.Textbox(label="Reihenfolge der Bausteine", interactive=False,
                             elem_id="room-notice-part-preview")
        with gr.Row():
            selected = gr.Dropdown(label="Baustein bearbeiten", elem_id="room-notice-part-select")
            replace_part = gr.Button("Baustein ersetzen", elem_id="room-notice-part-replace")
            earlier = gr.Button("Nach vorn", elem_id="room-notice-part-earlier")
            later = gr.Button("Nach hinten", elem_id="room-notice-part-later")
            delete = gr.Button("Entfernen", elem_id="room-notice-part-delete")
    draft = gr.State(())
    outputs = [draft, selected, preview, text, source]

    def render(parts, index=None, choices=None):
        labels = {value: label for label, value in (choices or ())}
        options = [(f"{i+1}. {part_label(part, labels)}", i) for i, part in enumerate(parts)]
        chosen = parts[index] if index is not None else None
        value = notice_part_reference(chosen) if chosen is not None else None
        source_update = value if choices is None else gr.update(choices=choices, value=value)
        return (tuple(parts), gr.update(choices=options, value=index),
                "".join(part_label(part, labels) for part in parts),
                chosen.value if chosen and chosen.kind == "text" else "", source_update)

    def bind(native, room, action, notice_kind, choices):
        action.change(lambda kind: gr.update(visible=kind == notice_kind), [action], [panel],
                      queue=False, show_progress="hidden")
        def refresh(raw, selected_room, current):
            options = choices(raw, selected_room)
            return gr.update(choices=options, value=current if current in {
                value for _, value in options} else None)
        gr.on([native.change, room.change], refresh, [native, room, source], [source],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        action.input(lambda kind: render(()) if kind != notice_kind else (gr.skip(),) * len(outputs),
                     [action], outputs, queue=False, show_progress="hidden")
        selected.input(lambda parts, index: render(parts, index)[3:], [draft, selected],
                       [text, source], queue=False, show_progress="hidden")
        source.input(lambda: "", [], [text], queue=False, show_progress="hidden")

        def mutate(raw, selected_room, parts, index, line, ref, op):
            try:
                allowed = choices(raw, selected_room)
                if op in ("add-text", "add-value", "replace"):
                    # Adding literal text resets both fields after the operation.
                    # Clearing the dropdown on each keystroke can arrive after
                    # the author already selected the next named value.
                    if op == "add-text" or op == "replace" and (line or ref is None):
                        part = NoticePart("text", line)
                    else:
                        if ref not in {value for _, value in allowed}:
                            raise ValueError("Bitte einen vorhandenen Wert oder Namen wählen.")
                        part = notice_part_from_choice(ref)
                    if op != "replace":
                        return render((*parts, part), choices=allowed)
                if index is None or not 0 <= index < len(parts):
                    raise ValueError("Bitte zuerst einen Baustein auswählen.")
                changed = list(parts)
                if op == "replace":
                    changed[index] = part
                elif op == "delete":
                    del changed[index]
                    index = None
                else:
                    other = index + (-1 if op == "earlier" else 1)
                    if 0 <= other < len(changed):
                        changed[index], changed[other] = changed[other], changed[index]
                        index = other
                return render(changed, index, allowed)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        for button, op in ((add_text, "add-text"), (add_value, "add-value"),
                           (replace_part, "replace"), (earlier, "earlier"), (later, "later"),
                           (delete, "delete")):
            button.click(lambda raw, selected_room, parts, index, line, ref, operation=op:
                         mutate(raw, selected_room, parts, index, line, ref, operation),
                         [native, room, draft, selected, text, source], outputs,
                         concurrency_id="notice-composer", concurrency_limit=1)

    return draft, outputs, render, bind
